"""Enmascarado, restauración y validación de placeholders de texto.

Los marcadores propios del motor de juego se sustituyen por tokens
`XPH{n}X` para que un proveedor automático no los altere. La validación
compara multiconjuntos: se permite reordenar, pero no perder, duplicar ni
inventar tokens.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping, Sequence

#: Token enmascarado, p. ej. `XPH0X`.
TOKEN_RE = re.compile(r"XPH\d+X")

#: Formatos estilo printf admitidos: `%s`, `%d`, `%(nombre)s`, `%(nombre)d`.
_FORMAT_RE = re.compile(r"%(?:\([^()\s]+\))?[sd]")

_INDEX_RE = re.compile(r"^XPH(\d+)X$")


def _add_token(tokens: list[str], value: str) -> str:
    """Añade `value` a la lista y devuelve su token."""
    tokens.append(value)
    return f"XPH{len(tokens) - 1}X"


def _match_bracket(text: str, start: int) -> int:
    """Devuelve el índice del `]` que cierra el `[` de `start`, o -1."""
    depth = 0
    for index in range(start, len(text)):
        char = text[index]
        if char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return index
    return -1


def mask(text: str) -> tuple[str, list[str]]:
    """Sustituye los placeholders de `text` por tokens.

    Devuelve `(texto_enmascarado, tokens)` donde `tokens[i]` es el texto
    original del token `XPH{i}X`.
    """
    tokens: list[str] = []
    out: list[str] = []
    index = 0
    length = len(text)

    while index < length:
        char = text[index]

        # Escapes de llave y corchete: `{{` y `[[` van antes que sus
        # respectivos bloques para no consumirlos como etiquetas.
        if char == "{" and text.startswith("{{", index):
            out.append(_add_token(tokens, "{{"))
            index += 2
            continue

        if char == "{":
            end = text.find("}", index + 1)
            if end != -1 and "{" not in text[index + 1 : end]:
                out.append(_add_token(tokens, text[index : end + 1]))
                index = end + 1
                continue

        if char == "[" and text.startswith("[[", index):
            out.append(_add_token(tokens, "[["))
            index += 2
            continue

        if char == "[":
            end = _match_bracket(text, index)
            if end != -1:
                out.append(_add_token(tokens, text[index : end + 1]))
                index = end + 1
                continue

        if char == "%" and text.startswith("%%", index):
            out.append(_add_token(tokens, "%%"))
            index += 2
            continue

        if char == "%":
            match = _FORMAT_RE.match(text, index)
            if match is not None:
                out.append(_add_token(tokens, match.group(0)))
                index = match.end()
                continue

        if char == "\\" and text.startswith("\\n", index):
            out.append(_add_token(tokens, "\\n"))
            index += 2
            continue

        out.append(char)
        index += 1

    return "".join(out), tokens


def restore(masked_text: str, replacements: Mapping[str, str]) -> str:
    """Sustituye cada `XPH{n}X` por su valor en `replacements`.

    Si un token no aparece en el mapa se deja intacto.
    """
    return TOKEN_RE.sub(
        lambda match: replacements.get(match.group(0), match.group(0)),
        masked_text,
    )


def unmask(masked_text: str, tokens: Sequence[str]) -> str:
    """Restaura los tokens en el orden en que los devolvió `mask`."""
    replacements = {f"XPH{index}X": token for index, token in enumerate(tokens)}
    return restore(masked_text, replacements)


def token_spans(text: str) -> list[tuple[int, int]]:
    """Posiciones `(inicio, fin)` de los tokens presentes en `text`."""
    return [(match.start(), match.end()) for match in TOKEN_RE.finditer(text)]


def validate(
    src_masked_tokens: str | Sequence[str],
    translated_text: str,
) -> bool:
    """Comprueba que el multiconjunto de tokens se conserva.

    `src_masked_tokens` puede ser el texto enmascarado o la lista de tokens
    originales devuelta por `mask()`.
    """
    expected: Counter[str] = Counter()

    if isinstance(src_masked_tokens, str):
        expected.update(TOKEN_RE.findall(src_masked_tokens))
    else:
        for index, token in enumerate(src_masked_tokens):
            match = _INDEX_RE.match(token) if isinstance(token, str) else None
            expected[match.group(0) if match else f"XPH{index}X"] += 1

    actual = Counter(TOKEN_RE.findall(translated_text))
    return expected == actual
