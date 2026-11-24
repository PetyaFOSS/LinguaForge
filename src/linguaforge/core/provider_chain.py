"""Cadena de proveedores con fallback, máscara y checkpoint por lote."""

from __future__ import annotations

import concurrent.futures
import logging
import math
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace

from linguaforge.core import placeholders
from linguaforge.core.config import DEFAULT_CHAIN_ORDER
from linguaforge.core.glossary import Glossary
from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.providers.base import TranslationProvider

#: Proveedores que operan con el texto tal cual (no son traducción automática).
_LOCAL_PROVIDER_IDS = frozenset({"glossary", "tm", "manual"})

#: Estados que se vuelven a procesar sin `--force`.
_REPROCESSABLE_STATUSES = frozenset({UnitStatus.PENDING, UnitStatus.ERROR})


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

        self.providers = self._order_providers(providers, order)
        self.fuzzy_threshold = fuzzy_threshold
        self.batch_size = batch_size
        self.max_workers = max_workers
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

        for batch_number, start in enumerate(
            range(0, len(eligible), self.batch_size),
            start=1,
        ):
            batch = eligible[start : start + self.batch_size]
            self._process_batch(batch, src_lang, tgt_lang, active)
            if checkpoint is not None:
                checkpoint(work_units, batch_number)

        return work_units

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
                indexed, replacements = self._run_automated(
                    provider,
                    candidates,
                    src_lang,
                    tgt_lang,
                )
            else:
                indexed = self._run_plain(provider, candidates, src_lang, tgt_lang)
                replacements = None

            self._apply_results(
                provider,
                candidates,
                indexed,
                replacements,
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
    ) -> tuple[dict[str, ProviderResult], dict[str, dict[str, str]]]:
        masked_units: list[TranslationUnit] = []
        replacements: dict[str, dict[str, str]] = {}

        for unit in units:
            masked, mapped = self._mask_unit(unit, provider)
            masked_units.append(replace(unit, source=masked))
            replacements[unit.id] = mapped

        masked_by_id = {unit.id: unit for unit in masked_units}
        results = self._run_chunks(provider, masked_units, src_lang, tgt_lang)
        indexed = self._index_results(results, set(masked_by_id))

        invalid = [
            unit_id
            for unit_id, result in indexed.items()
            if result.text is not None
            and not placeholders.validate(
                list(replacements[unit_id]),
                result.text,
            )
        ]

        if invalid:
            retry_units = [masked_by_id[unit_id] for unit_id in invalid]
            retry_results = self._run_chunks(
                provider,
                retry_units,
                src_lang,
                tgt_lang,
            )
            invalid_set = set(invalid)
            for result in retry_results:
                if result.unit_id in invalid_set:
                    indexed[result.unit_id] = result

        return indexed, replacements

    def _mask_unit(
        self,
        unit: TranslationUnit,
        provider: TranslationProvider,
    ) -> tuple[str, dict[str, str]]:
        masked, tokens = placeholders.mask(unit.source)
        replacements = {f"XPH{index}X": token for index, token in enumerate(tokens)}
        next_index = len(tokens)

        if self.glossary is not None and not provider.supports_glossary:
            reserved = placeholders.token_spans(masked)
            selected = [
                (start, end, entry)
                for start, end, entry in self.glossary.matches(masked)
                if not any(
                    token_start < end and start < token_end
                    for token_start, token_end in reserved
                )
            ]
            for start, end, entry in reversed(selected):
                token = f"XPH{next_index}X"
                next_index += 1
                masked = masked[:start] + token + masked[end:]
                replacements[token] = entry.target

        return masked, replacements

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
        replacements: Mapping[str, dict[str, str]] | None,
        final_ids: set[str],
        failed_ids: set[str],
        produced_ids: set[str],
        fuzzy: dict[str, tuple[str, float, str]],
    ) -> None:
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
            if replacements is not None:
                mapping = replacements[unit.id]
                if not placeholders.validate(list(mapping), text):
                    unit.target = unit.source
                    unit.status = UnitStatus.ERROR
                    unit.provider = provider.id
                    unit.confidence = 0.0
                    unit.notes = f"placeholders alterados por {provider.id}"
                    failed_ids.add(unit.id)
                    continue
                text = placeholders.restore(text, mapping)

            status = (
                result.status
                if isinstance(result.status, UnitStatus)
                else UnitStatus(result.status)
            )

            if status is UnitStatus.TM_FUZZY and not result.final:
                fuzzy[unit.id] = (text, result.confidence, provider.id)
                continue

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


def default_provider_order() -> list[str]:
    """Orden por defecto de la cadena (sección 7)."""
    return list(DEFAULT_CHAIN_ORDER)
