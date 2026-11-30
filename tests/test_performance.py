"""Perfiles de rendimiento de traducción local."""

from __future__ import annotations

import os

from linguaforge.core.performance import resolve_profile


def test_default_keeps_existing_behavior() -> None:
    assert resolve_profile(None) == {}
    assert resolve_profile("default") == {}
    assert resolve_profile("desconocido") == {}


def test_cpu_profiles_scale_threads_and_batch() -> None:
    cores = max(1, os.cpu_count() or 1)
    low = resolve_profile("bajo")
    medium = resolve_profile("medio")
    high = resolve_profile("alto")
    assert low["intra_threads"] == 1
    assert low["max_batch_size"] == 8
    assert medium["intra_threads"] == max(1, cores // 2)
    assert high["intra_threads"] == max(1, cores - 1)
    assert low["device"] == medium["device"] == high["device"] == "cpu"


def test_gpu_profile_requests_cuda() -> None:
    gpu = resolve_profile("gpu")
    assert gpu["device"] == "cuda"
    assert gpu["max_batch_size"] == 64
