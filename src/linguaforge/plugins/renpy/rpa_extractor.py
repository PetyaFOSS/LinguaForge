"""Lector y extractor de archivos RPA de Ren'Py (y variantes habituales).

Soporta RPA-1.0 (``.rpi`` con índice zlib/pickle al inicio, con datos
incrustados o en un ``.rpa`` hermano), RPA-2.0, RPA-3.0, y variantes de
autor frecuentes: RPA-3.2 (subclaves XOR), RPA-4.0, ALT-1.0, cabeceras
personalizadas con estructura RPA-3, índices sin comprimir y desplazamientos
de índice ligeramente alterados. Todo lo desconocido se rechaza con
``RpaError`` explícito; el índice se lee con un unpickler restringido.
"""

from __future__ import annotations

import codecs
import io
import os
import pickle
import re
import struct
import zlib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

_HEADER_VERSIONS = {
    "RPA-1.0",
    "RPA-2.0",
    "RPA-3.0",
    "RPA-3.2",
    "RPA-4.0",
    "ALT-1.0",
}
_ZLIB_PREFIXES = (b"\x78\x01", b"\x78\x5e", b"\x78\x9c", b"\x78\xda")
_GZIP_PREFIX = b"\x1f\x8b"
_PICKLE_PREFIXES = tuple(bytes([0x80, version]) for version in range(2, 6))
_MAX_INDEX_BYTES = 256 * 1024 * 1024
_ALT1_KEY = 0xDABE8DF0
_DRIVE_RE = re.compile(r"^[A-Za-z]:")
_ALLOWED_CODECS = {"latin1", "latin-1", "utf-8", "utf8", "ascii"}


def _is_zlib_stream(prefix: bytes) -> bool:
    if len(prefix) < 2:
        return False
    cmf, flg = prefix[0], prefix[1]
    if (cmf & 0x0F) != 8 or (cmf >> 4) > 7:
        return False
    return ((cmf << 8) + flg) % 31 == 0


class RpaError(Exception):
    """Archivo RPA inválido o no soportado."""


@dataclass(frozen=True, slots=True)
class RpaHeader:
    """Cabecera de un archivo RPA."""

    version: str
    index_offset: int
    key: int | None
    key_candidates: tuple[int, ...] = ()
    offset_candidates: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class RpaEntry:
    """Una entrada del índice: nombre y trozos (offset, longitud, prefijo)."""

    name: str
    chunks: tuple[tuple[int, int, bytes], ...]

    @property
    def size(self) -> int:
        return sum(length + len(start) for _, length, start in self.chunks)


def _safe_codecs_encode(value: object, encoding: str = "latin1") -> bytes:
    """Permite solo la codificación de bytes usada por pickle protocolo 2."""
    if isinstance(value, bytes):
        return value
    if not isinstance(value, str):
        raise pickle.UnpicklingError("objeto no permitido en _codecs.encode")
    name = str(encoding).lower()
    if name not in _ALLOWED_CODECS:
        raise pickle.UnpicklingError(f"codec no permitido: {encoding}")
    return codecs.encode(value, str(encoding))


class _SafeUnpickler(pickle.Unpickler):
    """Impide que un índice malicioso importe clases o ejecute código."""

    def find_class(self, module: str, name: str) -> object:
        if module in {"_codecs", "codecs"} and name == "encode":
            return _safe_codecs_encode
        raise pickle.UnpicklingError(
            f"clase no permitida en el índice RPA: {module}.{name}"
        )


def _safe_unpickle(raw: bytes) -> object:
    last_error: Exception | None = None
    for encoding in ("bytes", "latin-1"):
        try:
            return _SafeUnpickler(
                io.BytesIO(raw), encoding=encoding, errors="replace"
            ).load()
        except Exception as exc:
            last_error = exc
    assert last_error is not None
    raise last_error


def _parse_int_hex(token: str) -> int:
    text = token.strip()
    if text.lower().startswith("0x"):
        text = text[2:]
    if not text or len(text) > 32:
        raise ValueError(token)
    return int(text, 16)


def _unique(values: Iterable[int]) -> tuple[int, ...]:
    result: list[int] = []
    for value in values:
        number = int(value) & 0xFFFFFFFF
        if number not in result:
            result.append(number)
    return tuple(result)


def _hex_tokens(tokens: list[str]) -> list[int]:
    values: list[int] = []
    for token in tokens:
        try:
            values.append(_parse_int_hex(token))
        except ValueError:
            continue
    return values


def _xor_all(values: Iterable[int]) -> int:
    key = 0
    for value in values:
        key ^= value & 0xFFFFFFFF
    return key


def _parse_header_parts(parts: list[str]) -> RpaHeader:
    if len(parts) < 2:
        raise RpaError("cabecera RPA no reconocida")
    tag = parts[0]
    upper = tag.upper()

    if upper == "ALT-1.0":
        if len(parts) < 3:
            raise RpaError("cabecera ALT-1.0 incompleta")
        try:
            key = (_parse_int_hex(parts[1]) ^ _ALT1_KEY) & 0xFFFFFFFF
            offset = _parse_int_hex(parts[2])
        except ValueError as exc:
            raise RpaError("cabecera ALT-1.0 inválida") from exc
        candidates = [offset]
        key_candidates = [key]
        try:
            candidates.append(_parse_int_hex(parts[1]))
            key_candidates.append((_parse_int_hex(parts[2]) ^ _ALT1_KEY) & 0xFFFFFFFF)
        except ValueError:
            pass
        return RpaHeader(
            version="ALT-1.0",
            index_offset=offset,
            key=key,
            key_candidates=_unique(key_candidates),
            offset_candidates=tuple(dict.fromkeys(candidates)),
        )

    if upper in {"RPA-1.0", "RPA-2.0"}:
        try:
            offset = _parse_int_hex(parts[1])
        except ValueError as exc:
            raise RpaError(f"offset de índice {tag} inválido") from exc
        extra: list[int] = []
        if len(parts) >= 3:
            try:
                extra.append(_parse_int_hex(parts[2]))
            except ValueError:
                pass
        return RpaHeader(
            version=upper,
            index_offset=offset,
            key=None,
            key_candidates=(0,),
            offset_candidates=tuple(dict.fromkeys([offset, *extra])),
        )

    if upper in {"RPA-3.0", "RPA-3.2", "RPA-4.0"}:
        if len(parts) < 3:
            raise RpaError(f"cabecera {tag} sin clave")
        try:
            offset = _parse_int_hex(parts[1])
        except ValueError as exc:
            raise RpaError(f"offset de índice {tag} inválido") from exc
        hex_values = _hex_tokens(parts[2:])
        if not hex_values:
            raise RpaError(f"clave {tag} inválida")
        key_candidates: list[int] = []
        if upper == "RPA-3.2":
            subkeys = _hex_tokens(parts[3:])
            if subkeys:
                key_candidates.append(_xor_all(subkeys))
            key_candidates.extend(
                [hex_values[0], _xor_all(hex_values), 0]
            )
        elif upper == "RPA-4.0":
            key_candidates.extend(
                [hex_values[0], _xor_all(hex_values), 0]
            )
        else:
            key_candidates.extend([_xor_all(hex_values), hex_values[0], 0])
        key_candidates.append(offset)
        offset_candidates = [offset]
        if len(parts) >= 3:
            try:
                swapped = _parse_int_hex(parts[2])
                if swapped != offset:
                    offset_candidates.append(swapped)
                    key_candidates.append(swapped)
            except ValueError:
                pass
        if parts[1].isdigit():
            offset_candidates.append(int(parts[1], 10))
        if len(parts) >= 3 and parts[2].isdigit():
            key_candidates.append(int(parts[2], 10))
        primary_key = key_candidates[0]
        return RpaHeader(
            version=upper,
            index_offset=offset,
            key=primary_key,
            key_candidates=_unique(key_candidates),
            offset_candidates=tuple(dict.fromkeys(offset_candidates)),
        )

    if len(parts) >= 3:
        try:
            offset = _parse_int_hex(parts[1])
            first_key = _parse_int_hex(parts[2])
        except ValueError as exc:
            raise RpaError(
                "cabecera RPA no reconocida (se esperaba RPA-2.0/3.0 o variante)"
            ) from exc
        hex_values = _hex_tokens(parts[2:])
        keys = [first_key]
        if len(hex_values) > 1:
            keys.insert(0, _xor_all(hex_values))
        keys.append(offset)
        keys.append(0)
        offsets = [offset, first_key]
        for token, target in ((parts[1], "offset"), (parts[2], "key")):
            if token.isdigit():
                value = int(token, 10)
                if target == "offset":
                    offsets.append(value)
                else:
                    keys.append(value)
        return RpaHeader(
            version=tag,
            index_offset=offset,
            key=keys[0],
            key_candidates=_unique(keys),
            offset_candidates=tuple(dict.fromkeys(offsets)),
        )

    if upper.startswith(("RPA-", "ALT-")):
        try:
            offset = _parse_int_hex(parts[1])
        except ValueError as exc:
            raise RpaError(f"offset de índice {tag} inválido") from exc
        return RpaHeader(
            version=upper,
            index_offset=offset,
            key=None,
            key_candidates=(0,),
            offset_candidates=(offset,),
        )

    raise RpaError(
        "cabecera RPA no reconocida (se esperaba RPA-1.0/2.0/3.0 o variante)"
    )


def _parse_fixed_header(raw: bytes) -> RpaHeader | None:
    """Interpreta cabeceras con la magia cambiada pero el layout estándar.

    Ren'Py lee el offset y la clave por posiciones fijas (8:24 y 25:33), de
    modo que sustituir ``RPA-3.0 `` por otra etiqueta de 8 bytes sigue
    produciendo un archivo válido para el motor del juego.
    """
    line = raw.split(b"\n", 1)[0].rstrip(b"\r")
    if len(line) >= 33 and line[24:25] == b" ":
        offset_raw = line[8:24]
        key_raw = line[25:33]
        try:
            offset = int(offset_raw.decode("ascii"), 16)
            key = int(key_raw.decode("ascii"), 16) & 0xFFFFFFFF
        except (UnicodeDecodeError, ValueError):
            offset = -1
            key = 0
        if offset >= 0:
            magic = line[:8].decode("latin-1", "replace").strip()
            return RpaHeader(
                version=magic or "RPA-3.0",
                index_offset=offset,
                key=key,
                key_candidates=_unique([key, offset, _xor_all([key]), 0]),
                offset_candidates=tuple(dict.fromkeys([offset, key])),
            )
    if len(line) >= 24 and len(line) <= 25:
        try:
            offset = int(line[8:24].decode("ascii"), 16)
        except (UnicodeDecodeError, ValueError):
            return None
        magic = line[:8].decode("latin-1", "replace").strip()
        if not magic:
            return None
        return RpaHeader(
            version=magic,
            index_offset=offset,
            key=None,
            key_candidates=(0,),
            offset_candidates=(offset,),
        )
    return None


def _parse_header(raw: bytes) -> RpaHeader:
    text = raw.decode("latin-1", "replace").lstrip("\ufeff").strip()
    parts = text.split()
    if len(parts) < 2:
        raise RpaError(
            "cabecera RPA no reconocida (se esperaba RPA-2.0 o RPA-3.0)"
        )
    return _parse_header_parts(parts)


def _is_ascii_header(data: bytes) -> bool:
    line = data.split(b"\n", 1)[0].rstrip(b"\r")
    if not line or len(line) > 256:
        return False
    if b" " not in line or b"\x00" in line:
        return False
    return all(32 <= byte < 127 or byte in (9,) for byte in line)


def read_header(path: Path | str) -> RpaHeader:
    """Lee y valida la cabecera, sin tocar el índice."""
    rpa = Path(path)
    try:
        with rpa.open("rb") as handle:
            raw = handle.read(512)
    except OSError as exc:
        raise RpaError(f"no se pudo abrir el RPA: {exc}") from exc
    if not raw:
        raise RpaError("archivo RPA vacío")
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    suffix = rpa.suffix.lower()

    if _is_ascii_header(raw):
        line = raw.split(b"\n", 1)[0]
        try:
            return _parse_header(line)
        except RpaError as exc:
            fixed = _parse_fixed_header(raw)
            if fixed is not None:
                return fixed
            if (
                _is_zlib_stream(raw[:2])
                or raw[:2] in _ZLIB_PREFIXES
                or raw[:2] == _GZIP_PREFIX
                or raw[:1] == b"\x80"
                or raw.startswith((b"(d", b"(l", b"}"))
                or suffix == ".rpi"
            ):
                return RpaHeader(
                    version="RPA-1.0",
                    index_offset=0,
                    key=None,
                    key_candidates=(0,),
                    offset_candidates=(0,),
                )
            raise exc

    fixed = _parse_fixed_header(raw)
    if fixed is not None:
        return fixed

    if (
        _is_zlib_stream(raw[:2])
        or raw[:2] in _ZLIB_PREFIXES
        or raw[:2] == _GZIP_PREFIX
        or raw[:1] == b"\x80"
        or raw.startswith((b"(d", b"(l", b"}"))
        or suffix == ".rpi"
    ):
        if (
            raw[:1] == b"\x80"
            or raw.startswith((b"(d", b"(l", b"}"))
            or _is_zlib_stream(raw[:2])
            or raw[:2] in _ZLIB_PREFIXES
            or raw[:2] == _GZIP_PREFIX
            or suffix == ".rpi"
        ):
            return RpaHeader(
                version="RPA-1.0",
                index_offset=0,
                key=None,
                key_candidates=(0,),
                offset_candidates=(0,),
            )
    raise RpaError(
        "cabecera RPA no reconocida (se esperaba RPA-1.0/2.0/3.0 o variante)"
    )


def _read_index_object(path: Path, offset: int, *, max_output: int) -> object:
    """Lee y deserializa el índice en `offset` (zlib o pickle crudo)."""
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise RpaError(f"no se pudo leer el tamaño del RPA: {exc}") from exc
    if offset < 0 or offset >= size:
        raise RpaError("offset de índice RPA fuera del archivo")
    with path.open("rb") as handle:
        handle.seek(offset)
        prefix = handle.read(4)
    if not prefix:
        raise RpaError("índice RPA vacío")

    errors: list[str] = []
    if prefix[:2] == _GZIP_PREFIX:
        try:
            with path.open("rb") as handle:
                handle.seek(offset)
                decompressor = zlib.decompressobj(16 + zlib.MAX_WBITS)
                output = bytearray()
                while True:
                    chunk = handle.read(1024 * 1024)
                    if not chunk:
                        break
                    try:
                        piece = decompressor.decompress(
                            chunk, max_output - len(output) + 1
                        )
                    except zlib.error as exc:
                        raise RpaError(f"índice gzip inválido: {exc}") from exc
                    output.extend(piece)
                    if len(output) > max_output:
                        raise RpaError("índice RPA demasiado grande")
                    if decompressor.eof:
                        break
                if not decompressor.eof:
                    raise RpaError("flujo gzip del índice incompleto")
            return _safe_unpickle(bytes(output))
        except Exception as exc:
            errors.append(str(exc))

    if _is_zlib_stream(prefix[:2]) or prefix[:2] in _ZLIB_PREFIXES:
        try:
            with path.open("rb") as handle:
                handle.seek(offset)
                decompressor = zlib.decompressobj()
                output = bytearray()
                while True:
                    chunk = handle.read(1024 * 1024)
                    if not chunk:
                        break
                    try:
                        piece = decompressor.decompress(
                            chunk, max_output - len(output) + 1
                        )
                    except zlib.error as exc:
                        raise RpaError(f"índice zlib inválido: {exc}") from exc
                    output.extend(piece)
                    if len(output) > max_output:
                        raise RpaError("índice RPA demasiado grande")
                    if decompressor.eof:
                        break
                if not decompressor.eof:
                    raise RpaError("flujo zlib del índice incompleto")
            return _safe_unpickle(bytes(output))
        except Exception as exc:
            errors.append(str(exc))

    if prefix[:1] == b"\x80" or prefix.startswith((b"(d", b"(l", b"}")):
        try:
            with path.open("rb") as handle:
                handle.seek(offset)
                raw = handle.read(max_output + 1)
            if len(raw) > max_output:
                raise RpaError("índice RPA demasiado grande")
            return _safe_unpickle(raw)
        except Exception as exc:
            errors.append(str(exc))

    if not errors:
        errors.append("el índice no es un flujo zlib ni un pickle reconocible")
    raise RpaError("; ".join(errors))


def _normalize_chunks(
    value: object, key: int | None
) -> tuple[tuple[int, int, bytes], ...]:
    if isinstance(value, tuple):
        if value and isinstance(value[0], (tuple, list)):
            items = list(value)
        else:
            items = [value]
    elif isinstance(value, list):
        if not value:
            return ()
        if isinstance(value[0], (tuple, list)):
            items = value
        else:
            items = [value]
    else:
        raise RpaError("entrada de índice RPA con formato inválido")

    chunks: list[tuple[int, int, bytes]] = []
    mask = key & 0xFFFFFFFF if key is not None else None
    for chunk in items:
        if not isinstance(chunk, (tuple, list)) or len(chunk) not in (2, 3):
            raise RpaError("trozo de índice RPA con formato inválido")
        try:
            if isinstance(chunk[0], bool) or isinstance(chunk[1], bool):
                raise TypeError
            offset = int(chunk[0])
            length = int(chunk[1])
        except (TypeError, ValueError) as exc:
            raise RpaError("trozo de índice RPA con números inválidos") from exc
        if mask is not None:
            offset ^= mask
            length ^= mask
        start = chunk[2] if len(chunk) == 3 else b""
        if start is None:
            start = b""
        elif isinstance(start, (bytes, bytearray)):
            start = bytes(start)
        elif isinstance(start, str):
            start = start.encode("latin-1", "replace")
        elif isinstance(start, list):
            try:
                start = bytes(int(item) & 0xFF for item in start)
            except (TypeError, ValueError) as exc:
                raise RpaError("prefijo de índice RPA inválido") from exc
        else:
            start = str(start).encode("latin-1", "replace")
        if offset < 0 or length < 0:
            raise RpaError("trozo de índice RPA con offset/longitud negativos")
        chunks.append((offset, length, start))
    return tuple(chunks)


def _sibling_rpa(path: Path) -> Path | None:
    """Archivo de datos emparejado para un índice RPA-1 ``.rpi``."""
    if path.suffix.lower() != ".rpi":
        return None
    for suffix in (".rpa", ".RPA", ".Rpa"):
        candidate = path.with_suffix(suffix)
        if candidate.is_file():
            return candidate
    try:
        stem = path.stem.casefold()
        for candidate in path.parent.iterdir():
            if (
                candidate.is_file()
                and candidate.suffix.lower() == ".rpa"
                and candidate.stem.casefold() == stem
            ):
                return candidate
    except OSError:
        pass
    return None


def _decode_name(raw_name: object) -> str | None:
    if isinstance(raw_name, bytes):
        try:
            return raw_name.decode("utf-8")
        except UnicodeDecodeError:
            return raw_name.decode("latin-1", "replace")
    if isinstance(raw_name, str):
        return raw_name
    return None


def _build_index(
    raw_index: object,
    keys: Iterable[int | None],
    max_file_size: int,
) -> dict[str, RpaEntry] | None:
    if not isinstance(raw_index, dict):
        return None
    last_error: Exception | None = None
    for key in keys:
        try:
            index: dict[str, RpaEntry] = {}
            for raw_name, raw_chunks in raw_index.items():
                name = _decode_name(raw_name)
                if name is None:
                    continue
                chunks = _normalize_chunks(raw_chunks, key)
                for offset, length, _start in chunks:
                    if offset > max_file_size or offset + length > max_file_size:
                        raise RpaError("trozo de índice RPA fuera del archivo")
                index[name] = RpaEntry(name=name, chunks=chunks)
            return index
        except RpaError as exc:
            last_error = exc
            continue
    if last_error is not None:
        return None
    return None


def _candidate_keys(header: RpaHeader) -> tuple[int | None, ...]:
    values: list[int | None] = []
    for value in (header.key, *header.key_candidates, 0):
        if value is None:
            candidate: int | None = None
        else:
            candidate = value & 0xFFFFFFFF
        if candidate not in values:
            values.append(candidate)
    return tuple(values)


def _fallback_offsets(
    path: Path,
    header: RpaHeader,
    line_length: int,
    size: int,
) -> list[int]:
    """Offsets alternativos para cabeceras/índices de autor alterados."""
    found: list[int] = []

    def add(value: int) -> None:
        if 0 <= value < size and value not in found:
            found.append(value)

    add(0)
    add(line_length)
    for value in header.offset_candidates:
        add(value)
    for delta in (-4096, 4096, -34, 34, -36, 36, -96, 96):
        add(header.index_offset + delta)

    windows: list[tuple[int, int]] = []
    if size <= 16 * 1024 * 1024:
        windows.append((0, size))
    else:
        windows.append((0, min(size, 128 * 1024)))
        start = max(0, header.index_offset - 128 * 1024)
        end = min(size, header.index_offset + 128 * 1024)
        if end > start:
            windows.append((start, end))
        windows.append((max(0, size - 2 * 1024 * 1024), size))

    patterns = tuple(
        dict.fromkeys((*_ZLIB_PREFIXES, _GZIP_PREFIX, *_PICKLE_PREFIXES))
    )
    candidates: list[int] = []
    for start, end in windows:
        if end <= start:
            continue
        try:
            with path.open("rb") as handle:
                handle.seek(start)
                data = handle.read(end - start)
        except OSError:
            continue
        for pattern in patterns:
            position = data.find(pattern)
            while position != -1:
                candidates.append(start + position)
                if len(candidates) >= 256:
                    break
                position = data.find(pattern, position + 1)
            if len(candidates) >= 256:
                break
        if len(candidates) >= 256:
            break
    candidates.sort(
        key=lambda item: (abs(item - header.index_offset), item)
    )
    for position in candidates:
        add(position)
        if len(found) >= 300:
            break
    return found


def _looks_like_index_offset(
    path: Path, offset: int, keys: tuple[int | None, ...], max_size: int
) -> dict[str, RpaEntry] | None:
    try:
        raw = _read_index_object(
            path, offset, max_output=min(_MAX_INDEX_BYTES, 64 * 1024 * 1024)
        )
    except Exception:
        return None
    return _build_index(raw, keys, max_size)


def read_index(path: Path | str) -> dict[str, RpaEntry]:
    """Devuelve el índice desofuscado sin escribir nada."""
    rpa = Path(path)
    header = read_header(rpa)
    try:
        file_size = rpa.stat().st_size
    except OSError as exc:
        raise RpaError(f"no se pudo leer el RPA: {exc}") from exc
    sibling = _sibling_rpa(rpa)
    max_size = file_size
    if sibling is not None:
        try:
            max_size = max(max_size, sibling.stat().st_size)
        except OSError:
            pass
    keys = _candidate_keys(header)
    try:
        with rpa.open("rb") as handle:
            line_length = len(handle.readline(512))
    except OSError:
        line_length = 0

    primary_offsets: list[int] = []
    for value in (header.index_offset, *header.offset_candidates):
        if value not in primary_offsets:
            primary_offsets.append(value)

    last_error: Exception | None = None
    for offset in primary_offsets:
        try:
            raw_index = _read_index_object(
                rpa, offset, max_output=_MAX_INDEX_BYTES
            )
        except Exception as exc:
            last_error = exc
            continue
        built = _build_index(raw_index, keys, max_size)
        if built is not None:
            return built
        last_error = RpaError(
            "el índice no contiene trozos válidos para la clave indicada"
        )

    for offset in _fallback_offsets(rpa, header, line_length, file_size):
        if offset in primary_offsets:
            continue
        built = _looks_like_index_offset(rpa, offset, keys, max_size)
        if built is not None:
            return built

    detail = f": {last_error}" if last_error is not None else ""
    raise RpaError(
        f"no se pudo leer el índice RPA ({header.version}){detail}"
    )


def safe_relative_name(name: str) -> Path | None:
    """Convierte un nombre interno en ruta relativa segura o devuelve None."""
    if "\x00" in name:
        return None
    cleaned = name.replace("\\", "/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    cleaned = cleaned.lstrip("/")
    if _DRIVE_RE.match(cleaned):
        return None
    if any(ord(char) < 32 for char in cleaned):
        return None
    parts = PurePosixPath(cleaned).parts
    if not parts or any(
        part in {"", ".", ".."} or ":" in part for part in parts
    ):
        return None
    try:
        from linguaforge import platform as portability

        if portability.is_windows():
            for part in parts:
                if portability.invalid_filename_reason(part, windows=True):
                    return None
    except Exception:
        pass
    return Path(*parts)


_safe_relative = safe_relative_name


def _entry_fits(file_size: int, entry: RpaEntry) -> bool:
    return all(
        offset <= file_size and offset + length <= file_size
        for offset, length, _start in entry.chunks
    )


def read_entry(path: Path | str, entry: RpaEntry) -> bytes:
    """Lee una entrada completa del RPA sin escribir en disco."""
    rpa = Path(path)
    source_path = rpa
    sibling = _sibling_rpa(rpa)
    if sibling is not None:
        try:
            if _entry_fits(sibling.stat().st_size, entry):
                source_path = sibling
        except OSError:
            pass
    chunks: list[bytes] = []
    try:
        source = source_path.open("rb")
    except OSError as exc:
        raise RpaError(f"no se pudo abrir el RPA: {exc}") from exc
    with source:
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


def looks_like_archive_file(path: Path | str) -> bool:
    """True si el archivo parece un RPA, con cabecera o índice RPA-1."""
    candidate = Path(path)
    try:
        with candidate.open("rb") as handle:
            raw = handle.read(512)
    except OSError:
        return False
    if not raw:
        return False
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    if _is_ascii_header(raw):
        try:
            _parse_header(raw.split(b"\n", 1)[0])
            return True
        except RpaError:
            if _parse_fixed_header(raw) is not None:
                return True
    elif _parse_fixed_header(raw) is not None:
        return True
    if (
        _is_zlib_stream(raw[:2])
        or raw[:2] in _ZLIB_PREFIXES
        or raw[:2] == _GZIP_PREFIX
        or raw[:1] == b"\x80"
        or raw.startswith((b"(d", b"(l", b"}"))
    ):
        try:
            obj = _read_index_object(
                candidate, 0, max_output=min(_MAX_INDEX_BYTES, 16 * 1024 * 1024)
            )
            if not isinstance(obj, dict) or not obj:
                return False
            size = candidate.stat().st_size
            return _build_index(obj, (0,), size) is not None
        except Exception:
            return False
    return False


def write_archive(
    path: Path | str,
    files: Mapping[str, bytes],
    *,
    version: str = "RPA-3.0",
    key: int = 0xDEADBEEF,
) -> Path:
    """Escribe un RPA-1/2/3 estándar de forma atómica.

    No modifica archivos existentes salvo el destino, que se reemplaza de
    forma atómica. Las claves y el índice siguen el formato de Ren'Py.
    """
    if version not in {"RPA-1.0", "RPA-2.0", "RPA-3.0"}:
        raise RpaError("solo se puede escribir RPA-1.0, RPA-2.0 o RPA-3.0")
    target = Path(path)
    normalized_files: dict[str, bytes] = {}
    for name, content in files.items():
        normalized = safe_relative_name(name)
        if normalized is None:
            raise RpaError(f"ruta no segura en el archivo: {name}")
        posix_name = normalized.as_posix()
        if posix_name in normalized_files:
            raise RpaError(f"entrada duplicada: {posix_name}")
        normalized_files[posix_name] = bytes(content)

    if version == "RPA-1.0":
        data = b"".join(normalized_files.values())
        prefix_len = 0
        compressed = b""
        for _attempt in range(50):
            index: dict[str, list[tuple[int, int]]] = {}
            position = prefix_len
            for name, content in normalized_files.items():
                index[name] = [(position, len(content))]
                position += len(content)
            compressed = zlib.compress(pickle.dumps(index, protocol=4))
            if len(compressed) == prefix_len:
                break
            prefix_len = len(compressed)
        else:
            raise RpaError("no se pudo estabilizar el índice RPA-1.0")
        blob = compressed + data
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f"{target.name}.tmp-{os.getpid()}")
        temporary.write_bytes(blob)
        try:
            os.replace(temporary, target)
        except OSError as exc:
            temporary.unlink(missing_ok=True)
            raise RpaError(f"no se pudo publicar el RPA: {exc}") from exc
        return target

    header_name = version.encode("ascii")
    header_placeholder = (
        header_name + b" " + b"0" * 16 + b" " + f"{key & 0xFFFFFFFF:08x}".encode("ascii") + b"\n"
        if version == "RPA-3.0"
        else header_name + b" " + b"0" * 16 + b"\n"
    )
    payload = bytearray()
    real_index: dict[str, list[tuple[int, int]]] = {}
    for name, content in normalized_files.items():
        offset = len(header_placeholder) + len(payload)
        real_index[name] = [(offset, len(content))]
        payload.extend(content)
    if version == "RPA-3.0":
        masked_key = key & 0xFFFFFFFF
        real_index = {
            name: [(offset ^ masked_key, length ^ masked_key)]
            for name, chunks in real_index.items()
            for offset, length in chunks
        }
    compressed = zlib.compress(pickle.dumps(real_index, protocol=4))
    index_offset = len(header_placeholder) + len(payload)
    header = (
        b"RPA-3.0 "
        + f"{index_offset:016x}".encode("ascii")
        + b" "
        + f"{key & 0xFFFFFFFF:08x}".encode("ascii")
        + b"\n"
        if version == "RPA-3.0"
        else header_name
        + b" "
        + f"{index_offset:016x}".encode("ascii")
        + b"\n"
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f"{target.name}.tmp-{os.getpid()}")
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
    skip_existing: bool = False,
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
        relative = safe_relative_name(name)
        if relative is None:
            if warnings is not None:
                warnings.append(f"RPA: ruta no segura ignorada: {name}")
            continue
        target = target_root / relative
        if skip_existing and target.exists():
            continue
        try:
            root_resolved = target_root.resolve()
            parent_resolved = target.parent.resolve()
            inside = (
                parent_resolved == root_resolved
                or root_resolved in parent_resolved.parents
            )
            if not inside or target.is_symlink():
                if warnings is not None:
                    warnings.append(
                        f"RPA: ruta no segura ignorada: {name}"
                    )
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(read_entry(rpa, entry))
        except OSError as exc:
            if warnings is not None:
                warnings.append(f"RPA: no se pudo extraer {name}: {exc}")
            continue
        extracted.append(target)
    return extracted
