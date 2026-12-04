"""Perfiles de rendimiento para proveedores locales.

No intentan imponer un porcentaje exacto de CPU: traducen el perfil a un
número de hilos, tamaño de lote y dispositivo. Así el comportamiento es
predecible y no depende de medir la carga del sistema en cada momento.
"""

from __future__ import annotations

import os
from typing import Any

DEFAULT_PROFILE = "default"
PROFILE_LABELS = {
    "default": "Por defecto",
    "bajo": "Bajo",
    "medio": "Medio",
    "alto": "Alto",
    "gpu": "GPU",
}
PROFILE_IDS = tuple(PROFILE_LABELS)


def _cores() -> int:
    return max(1, os.cpu_count() or 1)


def resolve_profile(name: str | None) -> dict[str, Any]:
    """Devuelve opciones para OPUS-MT según el perfil.

    `default` no añade overrides para conservar el comportamiento histórico.
    """
    key = (name or DEFAULT_PROFILE).strip().lower()
    if key not in PROFILE_LABELS:
        key = DEFAULT_PROFILE
    if key == DEFAULT_PROFILE:
        return {}
    cores = _cores()
    if key == "bajo":
        return {
            "intra_threads": 1,
            "max_batch_size": 8,
            "device": "cpu",
            "chain_batch_size": 8,
            "adaptive_batches": True,
        }
    if key == "medio":
        return {
            "intra_threads": max(1, cores // 2),
            "max_batch_size": 32,
            "device": "cpu",
            "chain_batch_size": 32,
            "adaptive_batches": True,
        }
    if key == "alto":
        return {
            "intra_threads": max(1, cores - 1),
            "max_batch_size": 64,
            "device": "cpu",
            "chain_batch_size": 64,
            "adaptive_batches": True,
        }
    return {
        "intra_threads": 0,
        "max_batch_size": 64,
        "device": "cuda",
        "compute_type": "int8",
        "chain_batch_size": 64,
        "adaptive_batches": True,
    }
