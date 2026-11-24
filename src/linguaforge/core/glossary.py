"""Glosario bilingüe con importación/exportación CSV, JSON y TBX."""

from __future__ import annotations

import csv
import io
import json
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from linguaforge.core.errors import GlossaryError

CSV_HEADER = (
    "source",
    "target",
    "type",
    "case_sensitive",
    "whole_word",
    "priority",
    "note",
)

VALID_TYPES = frozenset({"term", "name", "slang", "dnt"})

_TBX_NS = "urn:iso:std:iso:30042:ed-2"
_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

_SEED_RESOURCE = ("data", "glossary_slang_en_es.csv")


def _local_name(tag: str) -> str:
    """Devuelve el nombre local de una etiqueta XML con o sin namespace."""
    return tag.rsplit("}", 1)[-1]


def _parse_bool(value: str | bool | None, default: bool = False) -> bool:
    """Convierte los valores booleanos aceptados en CSV/JSON/TBX."""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    text = value.strip().lower()
    if not text:
        return default
    if text in {"true", "1"}:
        return True
    if text in {"false", "0"}:
        return False
    raise ValueError(f"valor booleano inválido: {value!r}")


def _parse_priority(value: str | int | None, default: int = 0) -> int:
    """Convierte la prioridad a entero."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return default
    if isinstance(value, bool):
        raise ValueError(f"prioridad inválida: {value!r}")
    return int(value)


def _bool_text(value: bool) -> str:
    """Serializa un booleano como `true`/`false`."""
    return "true" if value else "false"


@dataclass(slots=True)
class GlossaryEntry:
    """Entrada de glosario."""

    source: str
    target: str
    type: str = "term"
    case_sensitive: bool = False
    whole_word: bool = False
    priority: int = 0
    note: str = ""

    def __post_init__(self) -> None:
        if self.type not in VALID_TYPES:
            raise GlossaryError(
                f"tipo de entrada inválido: {self.type!r} "
                f"(esperado uno de {sorted(VALID_TYPES)})"
            )
        if self.type == "dnt":
            self.target = self.source


@dataclass(slots=True)
class Glossary:
    """Colección de entradas de glosario."""

    entries: list[GlossaryEntry]

    def __init__(self, entries: list[GlossaryEntry] | None = None) -> None:
        self.entries = list(entries or [])

    def __len__(self) -> int:
        return len(self.entries)

    def __iter__(self) -> Iterator[GlossaryEntry]:
        return iter(self.entries)

    def add(self, entry: GlossaryEntry) -> None:
        """Añade una entrada."""
        self.entries.append(entry)

    # ---------------------------------------------------------------- carga

    @classmethod
    def load(cls, path: Path | str) -> Glossary:
        """Carga un glosario según la extensión del archivo."""
        file_path = Path(path)
        suffix = file_path.suffix.lower()
        if suffix == ".csv":
            return cls.load_csv(file_path)
        if suffix == ".json":
            return cls.load_json(file_path)
        if suffix == ".tbx":
            return cls.load_tbx(file_path)
        raise GlossaryError(f"formato de glosario no soportado: {file_path}")

    @classmethod
    def load_csv(cls, path: Path | str) -> Glossary:
        """Carga un glosario CSV con la cabecera canónica."""
        text = Path(path).read_text(encoding="utf-8-sig")
        return cls.from_csv_text(text)

    @classmethod
    def load_json(cls, path: Path | str) -> Glossary:
        """Carga un glosario JSON."""
        text = Path(path).read_text(encoding="utf-8-sig")
        return cls.from_json_text(text)

    @classmethod
    def load_tbx(cls, path: Path | str) -> Glossary:
        """Carga un glosario TBX."""
        text = Path(path).read_text(encoding="utf-8-sig")
        return cls.from_tbx_text(text)

    @classmethod
    def from_csv_text(cls, text: str) -> Glossary:
        """Parsea el contenido de un CSV de glosario."""
        stream = io.StringIO(text.lstrip("\ufeff"))
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != CSV_HEADER:
            raise GlossaryError(
                "cabecera CSV inválida: se esperaba "
                + ",".join(CSV_HEADER)
            )

        entries: list[GlossaryEntry] = []
        for line_number, row in enumerate(reader, start=2):
            try:
                entries.append(
                    GlossaryEntry(
                        source=(row.get("source") or "").strip(),
                        target=(row.get("target") or "").strip(),
                        type=(row.get("type") or "term").strip(),
                        case_sensitive=_parse_bool(row.get("case_sensitive")),
                        whole_word=_parse_bool(row.get("whole_word")),
                        priority=_parse_priority(row.get("priority")),
                        note=(row.get("note") or "").strip(),
                    )
                )
            except (GlossaryError, ValueError) as exc:
                raise GlossaryError(
                    f"glosario CSV, línea {line_number}: {exc}"
                ) from exc
        return cls(entries)

    @classmethod
    def from_json_text(cls, text: str) -> Glossary:
        """Parsea un glosario JSON (lista o `{"entries": [...]}`)."""
        try:
            data: Any = json.loads(text)
        except json.JSONDecodeError as exc:
            raise GlossaryError(f"JSON de glosario inválido: {exc}") from exc

        if isinstance(data, dict):
            raw_entries = data.get("entries")
        else:
            raw_entries = data
        if not isinstance(raw_entries, list):
            raise GlossaryError(
                "el JSON de glosario debe ser una lista o tener la clave 'entries'"
            )

        entries: list[GlossaryEntry] = []
        for index, item in enumerate(raw_entries):
            if not isinstance(item, dict):
                raise GlossaryError(f"entrada JSON {index} no es un objeto")
            try:
                entries.append(
                    GlossaryEntry(
                        source=str(item.get("source", "")).strip(),
                        target=str(item.get("target", "")).strip(),
                        type=str(item.get("type", "term")).strip(),
                        case_sensitive=_parse_bool(item.get("case_sensitive")),
                        whole_word=_parse_bool(item.get("whole_word")),
                        priority=_parse_priority(item.get("priority")),
                        note=str(item.get("note", "")).strip(),
                    )
                )
            except (GlossaryError, ValueError) as exc:
                raise GlossaryError(f"entrada JSON {index}: {exc}") from exc
        return cls(entries)

    @classmethod
    def from_tbx_text(cls, text: str) -> Glossary:
        """Parsea un TBX mínimo (pares en/es y descripciones opcionales)."""
        try:
            root = ET.fromstring(text)
        except ET.ParseError as exc:
            raise GlossaryError(f"TBX inválido: {exc}") from exc

        entries: list[GlossaryEntry] = []
        for concept in (node for node in root.iter() if _local_name(node.tag) == "conceptGrp"):
            props: dict[str, str] = {}
            for node in concept.iter():
                if _local_name(node.tag) == "descrip":
                    props[node.get("type", "")] = (node.text or "").strip()

            languages: list[str] = []
            for lang_group in (node for node in concept.iter() if _local_name(node.tag) == "langGrp"):
                term = next(
                    (node for node in lang_group.iter() if _local_name(node.tag) == "term"),
                    None,
                )
                if term is not None and (term.text or "").strip():
                    languages.append(term.text.strip())
            if len(languages) < 2:
                continue

            try:
                entries.append(
                    GlossaryEntry(
                        source=languages[0],
                        target=languages[1],
                        type=props.get("type", "term") or "term",
                        case_sensitive=_parse_bool(props.get("case_sensitive")),
                        whole_word=_parse_bool(props.get("whole_word")),
                        priority=_parse_priority(props.get("priority")),
                        note=props.get("note", ""),
                    )
                )
            except (GlossaryError, ValueError) as exc:
                raise GlossaryError(f"conceptGrp TBX inválido: {exc}") from exc
        return cls(entries)

    # ------------------------------------------------------------- escritura

    def save(self, path: Path | str) -> None:
        """Guarda el glosario según la extensión del archivo."""
        file_path = Path(path)
        suffix = file_path.suffix.lower()
        if suffix == ".csv":
            file_path.write_text(self.to_csv_text(), encoding="utf-8", newline="")
        elif suffix == ".json":
            file_path.write_text(self.to_json_text(), encoding="utf-8", newline="")
        elif suffix == ".tbx":
            file_path.write_text(self.to_tbx_text(), encoding="utf-8", newline="")
        else:
            raise GlossaryError(f"formato de glosario no soportado: {file_path}")

    def to_csv_text(self) -> str:
        """Serializa el glosario como CSV canónico."""
        stream = io.StringIO(newline="")
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(CSV_HEADER)
        for entry in self.entries:
            writer.writerow(
                [
                    entry.source,
                    entry.target,
                    entry.type,
                    _bool_text(entry.case_sensitive),
                    _bool_text(entry.whole_word),
                    str(entry.priority),
                    entry.note,
                ]
            )
        return stream.getvalue()

    def to_json_text(self) -> str:
        """Serializa el glosario como JSON con la clave `entries`."""
        payload = {
            "entries": [
                {
                    "source": entry.source,
                    "target": entry.target,
                    "type": entry.type,
                    "case_sensitive": entry.case_sensitive,
                    "whole_word": entry.whole_word,
                    "priority": entry.priority,
                    "note": entry.note,
                }
                for entry in self.entries
            ]
        }
        return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"

    def to_tbx_text(self, source_lang: str = "en", target_lang: str = "es") -> str:
        """Serializa el glosario como TBX 2.0 mínimo."""
        ET.register_namespace("", _TBX_NS)
        root = ET.Element(f"{{{_TBX_NS}}}tbx", {"version": "2.0"})
        header = ET.SubElement(root, f"{{{_TBX_NS}}}header")
        ET.SubElement(
            header,
            f"{{{_TBX_NS}}}adminGrp",
        )
        body = ET.SubElement(root, f"{{{_TBX_NS}}}body")

        for entry in self.entries:
            concept = ET.SubElement(body, f"{{{_TBX_NS}}}conceptGrp")
            descriptions = ET.SubElement(concept, f"{{{_TBX_NS}}}descripGrp")
            values = {
                "type": entry.type,
                "case_sensitive": _bool_text(entry.case_sensitive),
                "whole_word": _bool_text(entry.whole_word),
                "priority": str(entry.priority),
                "note": entry.note,
            }
            for key, value in values.items():
                node = ET.SubElement(
                    descriptions,
                    f"{{{_TBX_NS}}}descrip",
                    {"type": key},
                )
                node.text = value

            for lang, term_text in (
                (source_lang, entry.source),
                (target_lang, entry.target),
            ):
                lang_group = ET.SubElement(
                    concept,
                    f"{{{_TBX_NS}}}langGrp",
                    {_XML_LANG: lang},
                )
                term_group = ET.SubElement(lang_group, f"{{{_TBX_NS}}}termGrp")
                term = ET.SubElement(term_group, f"{{{_TBX_NS}}}term")
                term.text = term_text

        ET.indent(root, space="  ")
        return ET.tostring(root, encoding="unicode") + "\n"

    # ------------------------------------------------------------- consulta

    def lookup_exact(self, text: str) -> GlossaryEntry | None:
        """Busca una entrada cuya fuente coincida con la cadena completa."""
        needle = text.strip()
        candidates = [
            entry
            for entry in self.entries
            if entry.source
            and (
                entry.source == needle
                if entry.case_sensitive
                else entry.source.casefold() == needle.casefold()
            )
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda entry: (entry.priority, len(entry.source)))

    def matches(self, text: str) -> list[tuple[int, int, GlossaryEntry]]:
        """Devuelve las coincidencias no solapadas dentro de una frase.

        Si dos entradas compiten por el mismo tramo gana la de mayor
        `priority`; en empate, la fuente más larga.
        """
        candidates: list[tuple[int, int, GlossaryEntry]] = []
        for entry in self.entries:
            if not entry.source:
                continue
            pattern = re.escape(entry.source)
            if entry.whole_word:
                pattern = rf"(?<!\w){pattern}(?!\w)"
            flags = 0 if entry.case_sensitive else re.IGNORECASE
            for found in re.finditer(pattern, text, flags):
                candidates.append((found.start(), found.end(), entry))

        best_by_span: dict[tuple[int, int], GlossaryEntry] = {}
        for start, end, entry in candidates:
            current = best_by_span.get((start, end))
            if current is None or (
                entry.priority,
                len(entry.source),
            ) > (
                current.priority,
                len(current.source),
            ):
                best_by_span[(start, end)] = entry

        ordered = sorted(
            best_by_span.items(),
            key=lambda item: (
                -item[1].priority,
                -len(item[1].source),
                item[0][0],
            ),
        )

        selected: list[tuple[int, int, GlossaryEntry]] = []
        occupied: list[tuple[int, int]] = []
        for (start, end), entry in ordered:
            if any(
                start < other_end and other_start < end
                for other_start, other_end in occupied
            ):
                continue
            selected.append((start, end, entry))
            occupied.append((start, end))
        return sorted(selected, key=lambda item: item[0])


def load_seed_glossary() -> Glossary:
    """Carga el glosario semilla empaquetado con la distribución.

    Usa `importlib.resources` para que funcione también desde un wheel o un
    zip, nunca con rutas relativas al repositorio.
    """
    resource = resources.files("linguaforge") / _SEED_RESOURCE[0] / _SEED_RESOURCE[1]
    return Glossary.from_csv_text(resource.read_text(encoding="utf-8"))
