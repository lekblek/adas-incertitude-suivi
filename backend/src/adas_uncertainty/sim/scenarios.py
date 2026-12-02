"""Scénarios prédéfinis du protocole v1 (doc 10) et chargement YAML."""
from __future__ import annotations

from pathlib import Path

import yaml

from .models import NoiseConfig, OcclusionBlock, SimConfig

SEEDS = (11, 23, 37, 53, 71)


def _occ(n: int) -> list[OcclusionBlock]:
    return [OcclusionBlock(track=0, start=50, length=n), OcclusionBlock(track=1, start=90, length=n)]


def presets(seed: int = 42) -> dict[str, SimConfig]:
    base = {"n_frames": 150, "n_pedestrians": 3, "seed": seed}
    n4 = NoiseConfig(sigma_px=4.0)
    return {
        "noise_low": SimConfig(name="noise_low", noise=NoiseConfig(sigma_px=2.0), **base),
        "noise_high": SimConfig(name="noise_high", noise=NoiseConfig(sigma_px=8.0), **base),
        "hetero": SimConfig(
            name="hetero", noise=NoiseConfig(kind="heteroscedastic", sigma_px=2.0, gain=4.0), **base
        ),
        "dropout10": SimConfig(name="dropout10", noise=n4, dropout_rate=0.10, **base),
        "dropout30": SimConfig(name="dropout30", noise=n4, dropout_rate=0.30, **base),
        "occ5": SimConfig(name="occ5", noise=n4, occlusions=_occ(5), **base),
        "occ15": SimConfig(name="occ15", noise=n4, occlusions=_occ(15), **base),
        "jumps": SimConfig(name="jumps", noise=n4, jump_prob=0.02, **base),
        "crossing_fp": SimConfig(
            name="crossing_fp", noise=n4, crossing=True, false_positive_rate=0.3, **base
        ),
        "smoke": SimConfig(
            name="smoke", n_frames=60, n_pedestrians=2, seed=seed,
            noise=NoiseConfig(kind="heteroscedastic", sigma_px=2.0, gain=3.0),
            dropout_rate=0.1, occlusions=[OcclusionBlock(track=0, start=20, length=5)],
        ),
    }


def load_config(path: Path) -> SimConfig:
    return SimConfig.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def dump_config(cfg: SimConfig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(cfg.model_dump(mode="json"), sort_keys=True), encoding="utf-8")
