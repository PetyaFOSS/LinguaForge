"""Jerarquía de excepciones propias de LinguaForge.

Cada excepción puede llevar el código de salida que la CLI debe devolver
(sección 11 de la especificación).
"""

from __future__ import annotations


class LinguaForgeError(Exception):
    """Error base de LinguaForge (código de salida genérico: 1)."""

    exit_code: int = 1


class ConfigError(LinguaForgeError):
    """Configuración inválida o ausente."""


class UnitsFileError(LinguaForgeError):
    """`units.json` ilegible o con un esquema no soportado."""


class SdkNotFoundError(LinguaForgeError):
    """No se encontró el SDK del motor."""

    exit_code = 3


class EngineNotFoundError(LinguaForgeError):
    """Ningún plugin de motor reconoce la ruta."""

    exit_code = 4


class PluginApiError(LinguaForgeError):
    """Plugin incompatible con la API del núcleo."""


class GlossaryError(LinguaForgeError):
    """Glosario mal formado o en un formato no soportado."""


class TranslationMemoryError(LinguaForgeError):
    """Memoria de traducción mal formada o no disponible."""


class ProviderUnavailableError(LinguaForgeError):
    """Proveedor requerido no disponible."""

    exit_code = 5


class PlaceholderValidationError(LinguaForgeError):
    """Los placeholders de una traducción no coinciden con los del original."""

    exit_code = 6


class InjectionError(LinguaForgeError):
    """Una traducción no se puede serializar o inyectar de forma segura."""

    exit_code = 6
