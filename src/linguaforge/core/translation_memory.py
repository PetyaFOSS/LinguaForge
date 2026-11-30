"""Memoria de traducción en SQLite con búsqueda exacta y difusa."""

from __future__ import annotations

import csv
import io
import logging
import math
import sqlite3
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from difflib import SequenceMatcher
from collections.abc import Sequence
from pathlib import Path

from linguaforge.core.errors import TranslationMemoryError

logger = logging.getLogger(__name__)

_QUALITIES = frozenset({"human", "machine"})
_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    src_lang TEXT NOT NULL,
    tgt_lang TEXT NOT NULL,
    source_norm TEXT NOT NULL,
    source TEXT NOT NULL,
    target TEXT NOT NULL,
    quality TEXT NOT NULL,
    created_at TEXT NOT NULL,
    project TEXT,
    length INTEGER
)
"""

_UNIQUE_INDEX = (
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_entries_unique "
    "ON entries(src_lang, tgt_lang, source_norm, quality)"
)

_LENGTH_INDEX = (
    "CREATE INDEX IF NOT EXISTS idx_entries_length "
    "ON entries(src_lang, tgt_lang, length)"
)

CSV_HEADER = ("src_lang", "tgt_lang", "source", "target", "quality", "project")


def _normalize(text: str) -> str:
    """Colapsa espacios y recorta extremos."""
    return " ".join(text.split()).strip()


def _now() -> str:
    """Fecha UTC en formato ISO 8601."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _local_name(tag: str) -> str:
    """Nombre local de una etiqueta XML."""
    return tag.rsplit("}", 1)[-1]


@dataclass(slots=True)
class TMEntry:
    """Entrada almacenada en la memoria de traducción."""

    source: str
    target: str
    src_lang: str = "en"
    tgt_lang: str = "es"
    quality: str = "machine"
    project: str | None = None
    created_at: str | None = None

    def __post_init__(self) -> None:
        if self.quality not in _QUALITIES:
            raise TranslationMemoryError(
                f"calidad de TM inválida: {self.quality!r} "
                f"(esperado uno de {sorted(_QUALITIES)})"
            )


class TranslationMemory:
    """Una sola conexión SQLite por proceso, usada desde el hilo principal."""

    def __init__(
        self,
        db_path: Path | str,
        src_lang: str = "en",
        tgt_lang: str = "es",
    ) -> None:
        self.db_path = Path(db_path)
        self.default_src_lang = src_lang
        self.default_tgt_lang = tgt_lang
        self.default_max_candidates: int | None = None
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # check_same_thread=True (por defecto) impide escrituras desde hilos
        # de trabajo: la regla 7 de la especificación queda así reforzada.
        self._conn: sqlite3.Connection | None = sqlite3.connect(
            str(self.db_path),
            timeout=30.0,
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute(_SCHEMA)
        self._conn.execute(_UNIQUE_INDEX)
        columns = {
            str(row["name"])
            for row in self._conn.execute("PRAGMA table_info(entries)").fetchall()
        }
        if "length" not in columns:
            self._conn.execute("ALTER TABLE entries ADD COLUMN length INTEGER")
        self._conn.execute(
            "UPDATE entries SET length = length(source_norm) "
            "WHERE length IS NULL"
        )
        self._conn.execute(_LENGTH_INDEX)
        self._conn.commit()

    # ------------------------------------------------------------ conexión

    @property
    def journal_mode(self) -> str:
        """Modo de journal activo (`wal` en archivos)."""
        row = self._require_conn().execute("PRAGMA journal_mode").fetchone()
        return str(row[0]).lower() if row else ""

    def close(self) -> None:
        """Cierra la conexión (idempotente)."""
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def __enter__(self) -> TranslationMemory:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def _require_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            raise TranslationMemoryError("la memoria de traducción está cerrada")
        return self._conn

    # -------------------------------------------------------------- lectura

    def lookup_exact(
        self,
        text: str,
        src_lang: str | None = None,
        tgt_lang: str | None = None,
    ) -> TMEntry | None:
        """Devuelve la coincidencia exacta, prefiriendo `human`."""
        source_lang, target_lang = self._langs(src_lang, tgt_lang)
        row = self._require_conn().execute(
            """
            SELECT * FROM entries
            WHERE src_lang = ? AND tgt_lang = ? AND source_norm = ?
            ORDER BY CASE quality WHEN 'human' THEN 0 ELSE 1 END,
                     created_at DESC
            LIMIT 1
            """,
            (source_lang, target_lang, _normalize(text)),
        ).fetchone()
        return self._row_to_entry(row) if row is not None else None

    def lookup_fuzzy(
        self,
        text: str,
        threshold: float = 0.85,
        src_lang: str | None = None,
        tgt_lang: str | None = None,
        max_candidates: int | None = None,
    ) -> list[tuple[TMEntry, float]]:
        """Busca coincidencias difusas por encima de `threshold`.

        Antes de `SequenceMatcher` se prefiltra por longitud (±30 %) en SQL.
        Si `max_candidates` es mayor que 0 y hay más candidatos, se evalúan
        los de longitud más cercana al texto (desempate por `source_norm`).
        ``max_candidates=0`` desactiva el tope.
        """
        if not 0.0 <= threshold <= 1.0:
            raise TranslationMemoryError("el umbral difuso debe estar entre 0 y 1")
        if max_candidates is None:
            max_candidates = self.default_max_candidates
        if max_candidates is not None and max_candidates < 0:
            raise TranslationMemoryError(
                "max_candidates debe ser un entero >= 0"
            )
        source_lang, target_lang = self._langs(src_lang, tgt_lang)
        normalized = _normalize(text)
        minimum = int(len(normalized) * 0.7)
        maximum = math.ceil(len(normalized) * 1.3)

        where = (
            "src_lang = ? AND tgt_lang = ? "
            "AND length BETWEEN ? AND ?"
        )
        parameters = (source_lang, target_lang, minimum, maximum)
        rows: list[sqlite3.Row]
        if max_candidates is not None and max_candidates > 0:
            count_row = self._require_conn().execute(
                f"SELECT COUNT(*) FROM entries WHERE {where}",
                parameters,
            ).fetchone()
            count = int(count_row[0]) if count_row is not None else 0
            if count > max_candidates:
                logger.debug(
                    "TM fuzzy: %d candidatos descartados por tope %d",
                    count - max_candidates,
                    max_candidates,
                )
                rows = self._require_conn().execute(
                    f"""
                    SELECT * FROM entries
                    WHERE {where}
                    ORDER BY ABS(length - ?), source_norm, quality
                    LIMIT ?
                    """,
                    (*parameters, len(normalized), max_candidates),
                ).fetchall()
            else:
                rows = self._require_conn().execute(
                    f"SELECT * FROM entries WHERE {where}",
                    parameters,
                ).fetchall()
        else:
            rows = self._require_conn().execute(
                f"SELECT * FROM entries WHERE {where}",
                parameters,
            ).fetchall()

        best: dict[str, tuple[TMEntry, float]] = {}
        matcher = SequenceMatcher(None)
        matcher.set_seq2(normalized)
        for row in rows:
            matcher.set_seq1(row["source_norm"])
            if matcher.real_quick_ratio() < threshold:
                continue
            if matcher.quick_ratio() < threshold:
                continue
            ratio = matcher.ratio()
            if ratio < threshold:
                continue
            entry = self._row_to_entry(row)
            current = best.get(row["source_norm"])
            if current is None or self._prefer(entry, ratio, current[0], current[1]):
                best[row["source_norm"]] = (entry, ratio)

        return sorted(
            best.values(),
            key=lambda pair: (
                -pair[1],
                0 if pair[0].quality == "human" else 1,
                pair[0].source,
            ),
        )

    @staticmethod
    def _prefer(
        candidate: TMEntry,
        candidate_ratio: float,
        current: TMEntry,
        current_ratio: float,
    ) -> bool:
        """Prefiere `human`; a igualdad de calidad, mayor similitud."""
        candidate_rank = (0 if candidate.quality == "human" else 1, -candidate_ratio)
        current_rank = (0 if current.quality == "human" else 1, -current_ratio)
        return candidate_rank < current_rank

    def _langs(
        self,
        src_lang: str | None,
        tgt_lang: str | None,
    ) -> tuple[str, str]:
        source_lang = src_lang or self.default_src_lang
        target_lang = tgt_lang or self.default_tgt_lang
        if not source_lang or not target_lang:
            raise TranslationMemoryError("faltan los idiomas de origen o destino")
        return source_lang, target_lang

    @staticmethod
    def _row_to_entry(row: sqlite3.Row) -> TMEntry:
        return TMEntry(
            source=row["source"],
            target=row["target"],
            src_lang=row["src_lang"],
            tgt_lang=row["tgt_lang"],
            quality=row["quality"],
            project=row["project"],
            created_at=row["created_at"],
        )

    # ------------------------------------------------------------- escritura

    def add(self, entry: TMEntry) -> None:
        """Inserta o actualiza una entrada y hace commit."""
        self._insert(entry)
        self._require_conn().commit()

    def add_many(self, entries: Sequence[TMEntry]) -> int:
        """Inserta varias entradas con un único commit."""
        if not entries:
            return 0
        for entry in entries:
            self._insert(entry)
        self._require_conn().commit()
        return len(entries)

    def _insert(self, entry: TMEntry) -> None:
        """Inserta o actualiza sin commit (para importaciones por lotes)."""
        created_at = entry.created_at or _now()
        normalized = _normalize(entry.source)
        self._require_conn().execute(
            """
            INSERT INTO entries
                (src_lang, tgt_lang, source_norm, source, target, quality,
                 created_at, project, length)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(src_lang, tgt_lang, source_norm, quality)
            DO UPDATE SET
                source = excluded.source,
                target = excluded.target,
                created_at = excluded.created_at,
                project = excluded.project,
                length = excluded.length
            """,
            (
                entry.src_lang,
                entry.tgt_lang,
                normalized,
                entry.source,
                entry.target,
                entry.quality,
                created_at,
                entry.project,
                len(normalized),
            ),
        )

    # ------------------------------------------------------ importar/exportar

    def import_csv(self, path: Path | str) -> int:
        """Importa entradas desde CSV; devuelve cuántas se procesaron."""
        text = Path(path).read_text(encoding="utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        required = {"source", "target"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise TranslationMemoryError(
                "CSV de TM inválido: se esperan al menos las columnas "
                "source,target (opcionales: src_lang,tgt_lang,quality,project)"
            )

        count = 0
        for line_number, row in enumerate(reader, start=2):
            try:
                self._insert(
                    TMEntry(
                        source=row.get("source") or "",
                        target=row.get("target") or "",
                        src_lang=row.get("src_lang") or self.default_src_lang,
                        tgt_lang=row.get("tgt_lang") or self.default_tgt_lang,
                        quality=row.get("quality") or "machine",
                        project=row.get("project") or None,
                    )
                )
            except TranslationMemoryError as exc:
                raise TranslationMemoryError(
                    f"CSV de TM, línea {line_number}: {exc}"
                ) from exc
            count += 1
        self._require_conn().commit()
        return count

    def export_csv(self, path: Path | str) -> int:
        """Exporta todas las entradas a CSV; devuelve cuántas escribió."""
        rows = self._require_conn().execute(
            "SELECT * FROM entries ORDER BY src_lang, tgt_lang, source_norm, quality"
        ).fetchall()
        stream = io.StringIO(newline="")
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(CSV_HEADER)
        for row in rows:
            writer.writerow(
                [
                    row["src_lang"],
                    row["tgt_lang"],
                    row["source"],
                    row["target"],
                    row["quality"],
                    row["project"] or "",
                ]
            )
        Path(path).write_text(stream.getvalue(), encoding="utf-8", newline="")
        return len(rows)

    def import_tmx(self, path: Path | str) -> int:
        """Importa entradas desde TMX; empareja los dos primeros idiomas."""
        text = Path(path).read_text(encoding="utf-8-sig")
        try:
            root = ET.fromstring(text)
        except ET.ParseError as exc:
            raise TranslationMemoryError(f"TMX inválido: {exc}") from exc

        count = 0
        for translation_unit in (
            node for node in root.iter() if _local_name(node.tag) == "tu"
        ):
            quality = "machine"
            for node in translation_unit:
                if _local_name(node.tag) == "prop" and node.get("type") == "quality":
                    quality = (node.text or "machine").strip()
                    break

            languages: list[tuple[str, str]] = []
            for tuv in (
                node for node in translation_unit if _local_name(node.tag) == "tuv"
            ):
                language = tuv.get(_XML_LANG) or tuv.get("lang") or ""
                segment = next(
                    (node for node in tuv.iter() if _local_name(node.tag) == "seg"),
                    None,
                )
                if segment is not None:
                    languages.append((language, "".join(segment.itertext())))
            if len(languages) < 2:
                continue

            source_lang, source = languages[0]
            target_lang, target = languages[1]
            try:
                self._insert(
                    TMEntry(
                        source=source,
                        target=target,
                        src_lang=source_lang or self.default_src_lang,
                        tgt_lang=target_lang or self.default_tgt_lang,
                        quality=quality,
                    )
                )
            except TranslationMemoryError as exc:
                raise TranslationMemoryError(f"TMX: {exc}") from exc
            count += 1
        self._require_conn().commit()
        return count

    def export_tmx(self, path: Path | str) -> int:
        """Exporta todas las entradas a TMX 1.4; devuelve cuántas escribió."""
        rows = self._require_conn().execute(
            "SELECT * FROM entries ORDER BY src_lang, tgt_lang, source_norm, quality"
        ).fetchall()

        root = ET.Element("tmx", {"version": "1.4"})
        ET.SubElement(
            root,
            "header",
            {
                "creationtool": "LinguaForge",
                "creationtoolversion": "0.1.0",
                "datatype": "plaintext",
                "segtype": "sentence",
                "adminlang": "en",
                "srclang": "*all*",
                "o-tmf": "LinguaForge",
            },
        )
        body = ET.SubElement(root, "body")
        for row in rows:
            translation_unit = ET.SubElement(body, "tu")
            prop = ET.SubElement(
                translation_unit,
                "prop",
                {"type": "quality"},
            )
            prop.text = row["quality"]
            for language, text in (
                (row["src_lang"], row["source"]),
                (row["tgt_lang"], row["target"]),
            ):
                tuv = ET.SubElement(translation_unit, "tuv", {_XML_LANG: language})
                segment = ET.SubElement(tuv, "seg")
                segment.text = text

        ET.indent(root, space="  ")
        Path(path).write_text(
            ET.tostring(root, encoding="unicode") + "\n",
            encoding="utf-8",
            newline="",
        )
        return len(rows)

    def count(self) -> int:
        """Número de entradas almacenadas."""
        row = self._require_conn().execute("SELECT COUNT(*) FROM entries").fetchone()
        return int(row[0]) if row is not None else 0
