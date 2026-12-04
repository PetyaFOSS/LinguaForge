"""Cadena de proveedores con fallback, máscara y checkpoint por lote."""

from __future__ import annotations

import concurrent.futures
import logging
import math
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace

from linguaforge.core import placeholders
from linguaforge.core.config import DEFAULT_CHAIN_ORDER
from linguaforge.core.glossary import Glossary
from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.providers.base import TranslationProvider

#: Proveedores que operan con el texto tal cual (no son traducción automática).
_LOCAL_PROVIDER_IDS = frozenset({"glossary", "tm", "manual"})

#: Estados que se vuelven a procesar sin `--force`.
_REPROCESSABLE_STATUSES = frozenset({UnitStatus.PENDING, UnitStatus.ERROR})


@dataclass(slots=True)
class _Piece:
    """Tramo de una unidad enmascarada: literal o protegido."""

    protected: bool
    value: str
    token: str | None = None


@dataclass(slots=True)
class _MaskedUnit:
    """Resultado de enmascarar una unidad, con piezas para el respaldo."""

    masked: str
    tokens: dict[str, str]
    pieces: list[_Piece]


class ProviderChain:
    """Orquesta proveedores locales y automáticos sobre una lista de unidades."""

    def __init__(
        self,
        providers: Sequence[TranslationProvider],
        *,
        order: Sequence[str] | None = None,
        fuzzy_threshold: float = 0.85,
        batch_size: int = 32,
        max_workers: int = 1,
        glossary: Glossary | None = None,
        adaptive_batches: bool = False,
        batch_char_limit: int = 6000,
        request_timeout: float = 30.0,
        retry_backoff: Sequence[float] = (1.0, 2.0, 4.0),
        sleep: Callable[[float], None] = time.sleep,
        logger: logging.Logger | None = None,
    ) -> None:
        if not 0.0 <= fuzzy_threshold <= 1.0:
            raise ValueError("fuzzy_threshold debe estar entre 0 y 1")
        if batch_size < 1:
            raise ValueError("batch_size debe ser >= 1")
        if max_workers < 1:
            raise ValueError("max_workers debe ser >= 1")
        if batch_char_limit < 1:
            raise ValueError("batch_char_limit debe ser >= 1")

        self.providers = self._order_providers(providers, order)
        self.fuzzy_threshold = fuzzy_threshold
        self.batch_size = batch_size
        self.max_workers = max_workers
        self.adaptive_batches = adaptive_batches
        self.batch_char_limit = batch_char_limit
        self.glossary = glossary
        self.request_timeout = request_timeout
        self.retry_backoff = tuple(retry_backoff)
        self.sleep = sleep
        self.logger = logger or logging.getLogger("linguaforge.provider_chain")
        self.warnings: list[str] = []

    # --------------------------------------------------------------- orden

    @staticmethod
    def _order_providers(
        providers: Sequence[TranslationProvider],
        order: Sequence[str] | None,
    ) -> list[TranslationProvider]:
        by_id: dict[str, TranslationProvider] = {}
        for provider in providers:
            if provider.id in by_id:
                raise ValueError(f"proveedor duplicado: {provider.id}")
            by_id[provider.id] = provider

        if order is None:
            return list(providers)

        ordered: list[TranslationProvider] = []
        for provider_id in order:
            provider = by_id.pop(provider_id, None)
            if provider is not None:
                ordered.append(provider)
        ordered.extend(by_id.values())
        return ordered

    # ------------------------------------------------------------ público

    def translate(
        self,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
        *,
        force: bool = False,
        checkpoint: Callable[[list[TranslationUnit], int], None] | None = None,
        checkpoint_batch: (
            Callable[[list[TranslationUnit], int, list[TranslationUnit]], None]
            | None
        ) = None,
    ) -> list[TranslationUnit]:
        """Traduce las unidades elegibles por lotes y devuelve la lista.

        El checkpoint se invoca tras cada lote desde el hilo principal; la
        cadena nunca escribe archivos por sí misma.
        """
        self.warnings = []
        work_units = list(units)
        active = self._prepare_active(src_lang, tgt_lang)

        eligible = (
            list(work_units)
            if force
            else [unit for unit in work_units if unit.status in _REPROCESSABLE_STATUSES]
        )

        for batch_number, batch in enumerate(
            self._iter_batches(eligible),
            start=1,
        ):
            # Para cadenas cuya clave de inyección está en el idioma base,
            # `mt_source` guarda el texto que sí debe traducirse (por ejemplo
            # el inglés incluido por el juego). El proveedor ve ese texto y
            # luego se restaura la clave original.
            original_sources = {
                unit.id: unit.source
                for unit in batch
                if unit.mt_source and unit.mt_source != unit.source
            }
            for unit in batch:
                if unit.id in original_sources:
                    unit.source = unit.mt_source
            try:
                self._process_batch(batch, src_lang, tgt_lang, active)
            finally:
                for unit in batch:
                    original = original_sources.get(unit.id)
                    if original is not None:
                        unit.source = original
            if checkpoint_batch is not None:
                checkpoint_batch(work_units, batch_number, batch)
            elif checkpoint is not None:
                checkpoint(work_units, batch_number)

        return work_units

    def _iter_batches(
        self, units: Sequence[TranslationUnit]
    ) -> Iterable[list[TranslationUnit]]:
        """Lotes fijos o adaptados por cantidad de caracteres."""
        if not self.adaptive_batches:
            for start in range(0, len(units), self.batch_size):
                yield list(units[start : start + self.batch_size])
            return
        batch: list[TranslationUnit] = []
        chars = 0
        for unit in units:
            size = len(unit.source or "")
            if batch and (
                len(batch) >= self.batch_size
                or chars + size > self.batch_char_limit
            ):
                yield batch
                batch = []
                chars = 0
            batch.append(unit)
            chars += size
        if batch:
            yield batch

    # ----------------------------------------------------------- internos

    def _warn(self, message: str) -> None:
        self.warnings.append(message)
        self.logger.warning(message)

    def _prepare_active(
        self,
        src_lang: str,
        tgt_lang: str,
    ) -> list[TranslationProvider]:
        active: list[TranslationProvider] = []
        for provider in self.providers:
            try:
                available, reason = provider.is_available()
            except Exception as exc:  # disponibilidad nunca debe romper la cadena
                available, reason = False, str(exc)
            if not available:
                self._warn(f"{provider.id}: no disponible: {reason or 'sin motivo'}")
                continue

            try:
                supported = provider.supports(src_lang, tgt_lang)
            except Exception as exc:
                self._warn(f"{provider.id}: error comprobando idiomas: {exc}")
                continue
            if not supported:
                self._warn(
                    f"{provider.id}: no soporta {src_lang}->{tgt_lang}"
                )
                continue
            active.append(provider)
        return active

    def _process_batch(
        self,
        units: list[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
        active: Sequence[TranslationProvider],
    ) -> None:
        final_ids: set[str] = set()
        failed_ids: set[str] = set()
        produced_ids: set[str] = set()
        fuzzy: dict[str, tuple[str, float, str]] = {}

        for provider in active:
            candidates = [
                unit
                for unit in units
                if unit.id not in final_ids and unit.id not in failed_ids
            ]
            if not candidates:
                break

            if self._is_automated(provider):
                indexed, mask_infos = self._run_automated(
                    provider,
                    candidates,
                    src_lang,
                    tgt_lang,
                )
            else:
                indexed = self._run_plain(provider, candidates, src_lang, tgt_lang)
                mask_infos = None

            self._apply_results(
                provider,
                candidates,
                indexed,
                mask_infos,
                src_lang,
                tgt_lang,
                final_ids,
                failed_ids,
                produced_ids,
                fuzzy,
            )

        # La sugerencia difusa solo se usa si ningún proveedor posterior dio
        # una traducción para esa unidad.
        for unit in units:
            suggestion = fuzzy.get(unit.id)
            if (
                suggestion is None
                or unit.id in produced_ids
                or unit.id in failed_ids
            ):
                continue
            text, confidence, provider_id = suggestion
            if unit.status is UnitStatus.ERROR:
                unit.notes = None
            unit.target = text
            unit.status = UnitStatus.TM_FUZZY
            unit.provider = provider_id
            unit.confidence = confidence

    @staticmethod
    def _is_automated(provider: TranslationProvider) -> bool:
        return provider.id not in _LOCAL_PROVIDER_IDS

    def _run_plain(
        self,
        provider: TranslationProvider,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> dict[str, ProviderResult]:
        results = self._run_chunks(provider, list(units), src_lang, tgt_lang)
        return self._index_results(results, {unit.id for unit in units})

    def _run_automated(
        self,
        provider: TranslationProvider,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> tuple[dict[str, ProviderResult], dict[str, _MaskedUnit]]:
        masked_units: list[TranslationUnit] = []
        mask_infos: dict[str, _MaskedUnit] = {}

        for unit in units:
            info = self._mask_unit(unit, provider)
            mask_infos[unit.id] = info
            masked_units.append(replace(unit, source=info.masked))

        masked_by_id = {unit.id: unit for unit in masked_units}
        results = self._run_chunks(provider, masked_units, src_lang, tgt_lang)
        indexed = self._index_results(results, set(masked_by_id))
        return indexed, mask_infos

    @staticmethod
    def _placeholder_spans(source: str) -> list[tuple[int, int, str]]:
        """Posiciones de los placeholders fusionados en el texto original."""
        masked, tokens = placeholders.mask(source)
        spans = placeholders.token_spans(masked)
        located: list[tuple[int, int, str]] = []
        raw_position = 0
        masked_position = 0

        for token_index, (masked_start, masked_end) in enumerate(spans):
            raw_position += masked_start - masked_position
            original = tokens[token_index]
            located.append((raw_position, raw_position + len(original), original))
            raw_position += len(original)
            masked_position = masked_end
        return located

    def _mask_unit(
        self,
        unit: TranslationUnit,
        provider: TranslationProvider,
    ) -> _MaskedUnit:
        spans: list[tuple[int, int, str]] = self._placeholder_spans(unit.source)

        if self.glossary is not None and not provider.supports_glossary:
            reserved = [(start, end) for start, end, _ in spans]
            for start, end, entry in self.glossary.matches(unit.source):
                if any(
                    token_start < end and start < token_end
                    for token_start, token_end in reserved
                ):
                    continue
                spans.append((start, end, entry.target))

        spans.sort(key=lambda item: item[0])
        merged: list[tuple[int, int, str]] = []
        for start, end, replacement_text in spans:
            if merged and start == merged[-1][1]:
                previous = merged[-1]
                merged[-1] = (
                    previous[0],
                    end,
                    previous[2] + replacement_text,
                )
            else:
                merged.append((start, end, replacement_text))

        pieces: list[_Piece] = []
        tokens: dict[str, str] = {}
        last = 0
        for index, (start, end, replacement_text) in enumerate(merged):
            if start > last:
                pieces.append(_Piece(False, unit.source[last:start]))
            token = f"XPH{index}X"
            pieces.append(_Piece(True, replacement_text, token))
            tokens[token] = replacement_text
            last = end
        if last < len(unit.source):
            pieces.append(_Piece(False, unit.source[last:]))

        masked = "".join(
            piece.token if piece.protected and piece.token else piece.value
            for piece in pieces
        )
        return _MaskedUnit(masked=masked, tokens=tokens, pieces=pieces)

    def _run_chunks(
        self,
        provider: TranslationProvider,
        units: list[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        if not units:
            return []

        if provider.requires_network and self.max_workers > 1 and len(units) > 1:
            chunk_size = max(1, math.ceil(len(units) / self.max_workers))
            chunks = [
                units[index : index + chunk_size]
                for index in range(0, len(units), chunk_size)
            ]
            outcomes: list[tuple[list[ProviderResult], str | None]] = []
            with concurrent.futures.ThreadPoolExecutor(
                max_workers=min(self.max_workers, len(chunks))
            ) as executor:
                futures = [
                    executor.submit(
                        self._call_with_retries,
                        provider,
                        chunk,
                        src_lang,
                        tgt_lang,
                    )
                    for chunk in chunks
                ]
                for future in futures:
                    try:
                        outcomes.append(future.result())
                    except Exception as exc:  # pragma: no cover - defensivo
                        outcomes.append(([], str(exc)))
        else:
            outcomes = [
                self._call_with_retries(provider, units, src_lang, tgt_lang)
            ]

        results: list[ProviderResult] = []
        for partial, error in outcomes:
            results.extend(partial)
            if error:
                self._warn(f"{provider.id}: error: {error}")
        return results

    def _call_with_retries(
        self,
        provider: TranslationProvider,
        units: list[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> tuple[list[ProviderResult], str | None]:
        # Tres intentos en total para proveedores de red; los locales, uno.
        attempts = 3 if provider.requires_network else 1
        last_error: Exception | None = None

        for attempt in range(attempts):
            try:
                return self._call_once(provider, units, src_lang, tgt_lang), None
            except Exception as exc:
                last_error = exc
                if attempt + 1 < attempts and self.retry_backoff:
                    delay = self.retry_backoff[
                        min(attempt, len(self.retry_backoff) - 1)
                    ]
                    self.sleep(delay)

        return [], str(last_error) if last_error is not None else None

    def _call_once(
        self,
        provider: TranslationProvider,
        units: list[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        if provider.requires_network:
            executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            try:
                future = executor.submit(
                    provider.translate_batch,
                    units,
                    src_lang,
                    tgt_lang,
                )
                return future.result(timeout=self.request_timeout)
            finally:
                executor.shutdown(wait=False, cancel_futures=True)

        return provider.translate_batch(units, src_lang, tgt_lang)

    @staticmethod
    def _index_results(
        results: Sequence[ProviderResult],
        allowed_ids: set[str],
    ) -> dict[str, ProviderResult]:
        indexed: dict[str, ProviderResult] = {}
        for result in results:
            if not isinstance(result, ProviderResult):
                continue
            if result.unit_id not in allowed_ids:
                continue
            indexed.setdefault(result.unit_id, result)
        return indexed

    def _apply_results(
        self,
        provider: TranslationProvider,
        units: Sequence[TranslationUnit],
        indexed: Mapping[str, ProviderResult],
        mask_infos: Mapping[str, _MaskedUnit] | None,
        src_lang: str,
        tgt_lang: str,
        final_ids: set[str],
        failed_ids: set[str],
        produced_ids: set[str],
        fuzzy: dict[str, tuple[str, float, str]],
    ) -> None:
        invalid: list[TranslationUnit] = []

        for unit in units:
            if unit.id in failed_ids:
                continue
            result = indexed.get(unit.id)
            if result is None:
                continue
            if result.error:
                self._warn(f"{provider.id}: {result.error}")
                continue
            if result.text is None:
                continue

            text = result.text
            if mask_infos is not None:
                info = mask_infos[unit.id]
                if not placeholders.validate(list(info.tokens), text):
                    invalid.append(unit)
                    continue
                text = placeholders.restore(text, info.tokens)
                if placeholders.has_stray_chars(
                    info.masked,
                    placeholders.mask(text)[0],
                ):
                    invalid.append(unit)
                    continue

            self._apply_single(
                provider,
                unit,
                result,
                text,
                final_ids,
                produced_ids,
                fuzzy,
            )

        if invalid and mask_infos is not None:
            self._segment_fallback(
                provider,
                invalid,
                mask_infos,
                src_lang,
                tgt_lang,
                final_ids,
                failed_ids,
                produced_ids,
            )

    def _apply_single(
        self,
        provider: TranslationProvider,
        unit: TranslationUnit,
        result: ProviderResult,
        text: str,
        final_ids: set[str],
        produced_ids: set[str],
        fuzzy: dict[str, tuple[str, float, str]],
    ) -> None:
        status = (
            result.status
            if isinstance(result.status, UnitStatus)
            else UnitStatus(result.status)
        )

        if status is UnitStatus.TM_FUZZY and not result.final:
            fuzzy[unit.id] = (text, result.confidence, provider.id)
            return

        previous_status = unit.status
        unit.target = text
        unit.status = status
        unit.provider = provider.id
        unit.confidence = result.confidence
        if previous_status is UnitStatus.ERROR and status is not UnitStatus.ERROR:
            unit.notes = None
        produced_ids.add(unit.id)
        if result.final:
            final_ids.add(unit.id)

    def _segment_fallback(
        self,
        provider: TranslationProvider,
        units: Sequence[TranslationUnit],
        mask_infos: Mapping[str, _MaskedUnit],
        src_lang: str,
        tgt_lang: str,
        final_ids: set[str],
        failed_ids: set[str],
        produced_ids: set[str],
    ) -> None:
        segment_units: list[TranslationUnit] = []
        segment_ids: dict[str, dict[int, str]] = {}

        for unit in units:
            info = mask_infos[unit.id]
            spec: dict[int, str] = {}
            counter = 0
            for index, piece in enumerate(info.pieces):
                if piece.protected:
                    continue
                core = piece.value.strip()
                if not core or not any(char.isalpha() for char in core):
                    continue
                segment_id = f"{unit.id}#seg{counter}"
                counter += 1
                spec[index] = segment_id
                segment_units.append(
                    replace(
                        unit,
                        id=segment_id,
                        source=core,
                        target=None,
                        status=UnitStatus.PENDING,
                        provider=None,
                        confidence=0.0,
                        notes=None,
                    )
                )
            segment_ids[unit.id] = spec

        results = (
            self._run_chunks(provider, segment_units, src_lang, tgt_lang)
            if segment_units
            else []
        )
        indexed = self._index_results(
            results,
            {segment.id for segment in segment_units},
        )

        for unit in units:
            info = mask_infos[unit.id]
            spec = segment_ids[unit.id]
            pieces_out: list[str] = []
            ok = True

            for index, piece in enumerate(info.pieces):
                if piece.protected:
                    pieces_out.append(piece.value)
                    continue
                segment_id = spec.get(index)
                if segment_id is None:
                    pieces_out.append(piece.value)
                    continue

                result = indexed.get(segment_id)
                if result is None or result.error or result.text is None:
                    ok = False
                    break

                core = piece.value.strip()
                leading = piece.value[: len(piece.value) - len(piece.value.lstrip())]
                trailing = piece.value[len(piece.value.rstrip()) :]
                translated = self._adjust_punctuation(core, result.text.strip())
                pieces_out.append(f"{leading}{translated}{trailing}")

            if not ok:
                self._set_placeholder_error(unit, provider, failed_ids)
                continue

            final_text = "".join(pieces_out)
            if placeholders.has_stray_chars(
                info.masked,
                placeholders.mask(final_text)[0],
            ):
                self._set_placeholder_error(unit, provider, failed_ids)
                continue

            unit.target = final_text
            unit.status = UnitStatus.MT
            unit.provider = provider.id
            unit.confidence = 0.4
            unit.notes = "traducción por segmentos"
            produced_ids.add(unit.id)
            final_ids.add(unit.id)

    @staticmethod
    def _adjust_punctuation(original: str, translated: str) -> str:
        """Ajusta el punto final de un tramo traducido a la puntuación original."""
        original = original.strip()
        translated = translated.strip()
        if not original or not translated:
            return translated

        if original[-1] in ",:;" and translated[-1] in ".-":
            translated = translated[:-1] + original[-1]
        if original[-1] not in ".!?…" and translated.endswith("."):
            translated = translated[:-1]
        return translated

    @staticmethod
    def _set_placeholder_error(
        unit: TranslationUnit,
        provider: TranslationProvider,
        failed_ids: set[str],
    ) -> None:
        unit.target = unit.source
        unit.status = UnitStatus.ERROR
        unit.provider = provider.id
        unit.confidence = 0.0
        unit.notes = f"placeholders alterados por {provider.id}"
        failed_ids.add(unit.id)


def default_provider_order() -> list[str]:
    """Orden por defecto de la cadena (sección 7)."""
    return list(DEFAULT_CHAIN_ORDER)
