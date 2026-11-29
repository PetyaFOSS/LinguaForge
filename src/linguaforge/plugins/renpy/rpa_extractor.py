"""Lector y extractor mínimo de archivos RPA-2.0 y RPA-3.0."""

from __future__ import annotations

import io
import os
import pickle
import struct
import zlib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

_HEADER_VERSIONS = {"RPA-1.0", "RPA-2.0", "RPA-3.0"}


class RpaError(Exception):
    """Archivo RPA inválido o no soportado."""


@dataclass(frozen=True, slots=True)
class RpaHeader:
    """Cabecera de un archivo RPA."""

    version: str
    index_offset: int
    key: int | None


@dataclass(frozen=True, slots=True)
class RpaEntry:
    """Una entrada del índice: nombre y trozos (offset, longitud, prefijo)."""

    name: str
    chunks: tuple[tuple[int, int, bytes], ...]

    @property
    def size(self) -> int:
        return sum(length + len(start) for _, length, start in self.chunks)


class _SafeUnpickler(pickle.Unpickler):
    """Impide que un índice malicioso importe clases o ejecute código."""

    def find_class(self, module: str, name: str) -> object:
        raise pickle.UnpicklingError(
            f"clase no permitida en el índice RPA: {module}.{name}"
        )


def _parse_header(raw: bytes) -> RpaHeader:
    parts = raw.decode("ascii", "replace").strip().split()
    if len(parts) < 2 or parts[0] not in _HEADER_VERSIONS:
        raise RpaError("cabecera RPA no reconocida (se esperaba RPA-2.0 o RPA-3.0)")
    version = parts[0]
    try:
        index_offset = int(parts[1], 16)
    except ValueError as exc:
        raise RpaError("offset de índice RPA inválido") from exc
    key: int | None = None
    if version == "RPA-1.0":
        return RpaHeader(version=version, index_offset=index_offset, key=None)
    if version == "RPA-3.0":
        if len(parts) < 3:
            raise RpaError("cabecera RPA-3.0 sin clave")
        try:
            raw_key = int(parts[2], 16) & 0xFFFFFFFF
            key = struct.unpack("<I", struct.pack("<I", raw_key))[0]
        except (ValueError, struct.error) as exc:
            raise RpaError("clave RPA-3.0 inválida") from exc
    return RpaHeader(version=version, index_offset=index_offset, key=key)


def read_header(path: Path | str) -> RpaHeader:
    """Lee y valida la cabecera, sin tocar el índice."""
    with Path(path).open("rb") as handle:
        raw = handle.readline(64)
    return _parse_header(raw)


def _read_index_pickle(path: Path, header: RpaHeader) -> object:
    with path.open("rb") as handle:
        handle.seek(header.index_offset)
        compressed = handle.read()
    raw: bytes | None = None
    try:
        raw = zlib.decompress(compressed)
    except zlib.error:
        # RPA-1.0/archivos personalizados antiguos pueden guardar el pickle
        # sin compresión; se prueba como compatibilidad, no como RPA normal.
        raw = compressed
    try:
        return _SafeUnpickler(io.BytesIO(raw)).load()
    except Exception as exc:
        raise RpaError(f"no se pudo leer el índice RPA: {exc}") from exc


def _normalize_chunks(value: object, key: int | None) -> tuple[tuple[int, int, bytes], ...]:
    if isinstance(value, tuple):
        value = [value]
    if not isinstance(value, list):
        raise RpaError("entrada de índice RPA con formato inválido")
    chunks: list[tuple[int, int, bytes]] = []
    for chunk in value:
        if not isinstance(chunk, (tuple, list)) or len(chunk) not in (2, 3):
            raise RpaError("trozo de índice RPA con formato inválido")
        try:
            offset = int(chunk[0])
            length = int(chunk[1])
        except (TypeError, ValueError) as exc:
            raise RpaError("trozo de índice RPA con números inválidos") from exc
        if key is not None:
            offset ^= key
            length ^= key
        start = chunk[2] if len(chunk) == 3 else b""
        if start is None:
            start = b""
        elif not isinstance(start, (bytes, bytearray)):
            start = str(start).encode("latin-1")
        if offset < 0 or length < 0:
            raise RpaError("trozo de índice RPA con offset/longitud negativos")
        chunks.append((offset, length, bytes(start)))
    return tuple(chunks)


def read_index(path: Path | str) -> dict[str, RpaEntry]:
    """Devuelve el índice desofuscado sin escribir nada."""
    rpa = Path(path)
    header = read_header(rpa)
    raw_index = _read_index_pickle(rpa, header)
    if not isinstance(raw_index, dict):
        raise RpaError("el índice RPA no es un diccionario")
    index: dict[str, RpaEntry] = {}
    for raw_name, raw_chunks in raw_index.items():
        if isinstance(raw_name, bytes):
            name = raw_name.decode("utf-8", "replace")
        elif isinstance(raw_name, str):
            name = raw_name
        else:
            continue
        index[name] = RpaEntry(
            name=name,
            chunks=_normalize_chunks(raw_chunks, header.key),
        )
    return index


def _safe_relative(name: str) -> Path | None:
    if "\x00" in name:
        return None
    cleaned = name.replace("\\", "/").lstrip("/")
    parts = PurePosixPath(cleaned).parts
    if not parts or any(part in {"", ".", ".."} for part in parts):
        return None
    return Path(*parts)


def read_entry(path: Path | str, entry: RpaEntry) -> bytes:
    """Lee una entrada completa del RPA sin escribir en disco."""
    rpa = Path(path)
    chunks: list[bytes] = []
    with rpa.open("rb") as source:
        for offset, length, start in entry.chunks:
            if start:
                chunks.append(start)
            source.seek(offset)
            remaining = length
            while remaining > 0:
                data = source.read(min(1024 * 1024, remaining))
                if not data:
                    raise RpaError(
                        f"el archivo RPA terminó antes de {entry.name}"
                    )
                chunks.append(data)
                remaining -= len(data)
    return b"".join(chunks)


def write_archive(
    path: Path | str,
    files: Mapping[str, bytes],
    *,
    version: str = "RPA-3.0",
    key: int = 0xDEADBEEF,
) -> Path:
    """Escribe un RPA-2/3 estándar de forma atómica.

    No modifica archivos existentes salvo el destino, que se reemplaza de
    forma atómica. Las claves y el índice siguen el formato de Ren'Py.
    """
    if version not in {"RPA-1.0", "RPA-2.0", "RPA-3.0"}:
        raise RpaError("solo se puede escribir RPA-1.0, RPA-2.0 o RPA-3.0")
    target = Path(path)
    data = bytearray()
    index: dict[str, list[tuple[int, int]]] = {}
    for name, content in files.items():
        safe = _safe_relative(name)
        if safe is None:
            raise RpaError(f"ruta no segura en el archivo: {name}")
        normalized = safe.as_posix()
        if normalized in index:
            raise RpaError(f"entrada duplicada: {normalized}")
        offset = 0
        length = len(content)
        index[normalized] = [(offset, length)]
        data.extend(content)
    header_name = version.encode("ascii")
    header_placeholder = (
        header_name + b" " + b"0" * 16 + b" " + f"{key:08x}".encode("ascii") + b"\n"
        if version == "RPA-3.0"
        else header_name + b" " + b"0" * 16 + b"\n"
    )
    # Los offsets se calculan después de conocer el tamaño real de la cabecera.
    payload = bytearray()
    real_index: dict[str, list[tuple[int, int]]] = {}
    for name, content in files.items():
        normalized = _safe_relative(name)
        if normalized is None:
            raise RpaError(f"ruta no segura en el archivo: {name}")
        posix_name = normalized.as_posix()
        offset = len(header_placeholder) + len(payload)
        real_index[posix_name] = [(offset, len(content))]
        payload.extend(content)
    if version == "RPA-3.0":
        real_index = {
            name: [(offset ^ key, length ^ key)]
            for name, chunks in real_index.items()
            for offset, length in chunks
        }
    compressed = zlib.compress(pickle.dumps(real_index, protocol=4))
    index_offset = len(header_placeholder) + len(payload)
    header = (
        b"RPA-3.0 "
        + f"{index_offset:016x}".encode("ascii")
        + b" "
        + f"{key:08x}".encode("ascii")
        + b"\n"
        if version == "RPA-3.0"
        else header_name
        + b" "
        + f"{index_offset:016x}".encode("ascii")
        + b"\n"
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_bytes(header + bytes(payload) + compressed)
    try:
        os.replace(temporary, target)
    except OSError as exc:
        temporary.unlink(missing_ok=True)
        raise RpaError(f"no se pudo publicar el RPA: {exc}") from exc
    return target


def rewrite_archive(
    source: Path | str,
    destination: Path | str,
    replacements: Mapping[str, bytes] | None = None,
    *,
    version: str | None = None,
    key: int | None = None,
) -> Path:
    """Reescribe una copia del RPA con entradas sustituidas/añadidas."""
    source_path = Path(source)
    header = read_header(source_path)
    replacement = dict(replacements or {})
    files: dict[str, bytes] = {}
    for name, entry in read_index(source_path).items():
        if name in replacement:
            files[name] = replacement.pop(name)
        else:
            files[name] = read_entry(source_path, entry)
    files.update(replacement)
    target_version = version or (
        header.version
        if header.version in {"RPA-1.0", "RPA-2.0", "RPA-3.0"}
        else "RPA-3.0"
    )
    return write_archive(
        destination,
        files,
        version=target_version,
        key=key if key is not None else (header.key or 0xDEADBEEF),
    )


def extract(
    path: Path | str,
    destination: Path | str,
    *,
    suffixes: Iterable[str] | None = None,
    warnings: list[str] | None = None,
) -> list[Path]:
    """Extrae las entradas seleccionadas; nunca escribe fuera de `destination`."""
    rpa = Path(path)
    target_root = Path(destination)
    target_root.mkdir(parents=True, exist_ok=True)
    suffix_set = (
        tuple(suffix.lower() for suffix in suffixes)
        if suffixes is not None
        else None
    )
    extracted: list[Path] = []
    for name, entry in read_index(rpa).items():
        if suffix_set is not None and not name.lower().endswith(suffix_set):
            continue
        relative = _safe_relative(name)
        if relative is None:
            if warnings is not None:
                warnings.append(f"RPA: ruta no segura ignorada: {name}")
            continue
        target = target_root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(read_entry(rpa, entry))
        extracted.append(target)
    return extracted
