"""Réglage sur validation et entraînement du modèle appris, sur SIMULATION (protocole pré-enregistré).

Seules les graines d'entraînement (1001-1012) et de validation (2001-2004) sont lues ici ;
les graines d'évaluation (11, 23, 37, 53, 71) ne sont jamais générées dans ce module.
"""
from __future__ import annotations

import itertools
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from adas_uncertainty.common import atomic_write_text, canonical_json, config_hash, sha256_file
from adas_uncertainty.evaluation.basic import evaluate_locked
from adas_uncertainty.learning.dataset import from_simulation
from adas_uncertainty.learning.train import TrainConfig, train_model
from adas_uncertainty.sim.generator import generate
from adas_uncertainty.sim.models import SimOutput
from adas_uncertainty.sim.scenarios import SEEDS, presets
from adas_uncertainty.tracking.engine import TrackerParams, run_tracker
from adas_uncertainty.tracking.kalman import KalmanParams
from adas_uncertainty.tracking.providers import ConfidenceR, FixedR, RProvider

TRAIN_SEEDS = tuple(range(1001, 1013))
VAL_SEEDS = (2001, 2002, 2003, 2004)
SCENARIOS = [k for k in presets() if k != "smoke"]
DEGRADED_SCORE_THRESHOLD = 0.6


def make_scenes(seeds: tuple[int, ...]) -> list[SimOutput]:
    assert not set(seeds) & set(SEEDS), "les graines d'évaluation sont interdites ici"
    return [generate(presets(s)[k]) for s in seeds for k in SCENARIOS]


def val_nll(scenes: list[SimOutput], prov: RProvider, params: TrackerParams) -> float:
    vals = []
    for o in scenes:
        rec = run_tracker(o.scene, prov, params, "locked", o.ground_truth.oracle_assoc)
        m = evaluate_locked(o, rec, DEGRADED_SCORE_THRESHOLD)["all"]
        vals.append(m["nll"])
    arr = np.array(vals)
    return float(np.nanmean(arr)) if np.isfinite(arr).any() else math.inf


def tune(val: list[SimOutput], log: list[dict[str, Any]]) -> dict[str, Any]:
    def params(q: float, p0: tuple[float, float, float, float]) -> TrackerParams:
        return TrackerParams(kalman=KalmanParams(q=q, p0_std=p0), max_gap=5)

    p0_def = (10.0, 10.0, 30.0, 30.0)
    best: tuple[float, Any] = (math.inf, None)
    # étape 1 : Q x sigma de A
    for q, s in itertools.product((3.0, 10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0, 10000.0, 30000.0), (2.0, 3.0, 4.0, 6.0, 8.0)):
        v = val_nll(val, FixedR(s), params(q, p0_def))
        log.append({"stage": 1, "q": q, "sigma_fixed": s, "val_nll": v})
        if v < best[0]:
            best = (v, (q, s))
    q, s = best[1]
    # étape 2 : P0 (Q et sigma fixés)
    best2: tuple[float, Any] = (math.inf, None)
    for pp, pv in itertools.product((5.0, 10.0, 20.0), (15.0, 30.0, 60.0)):
        p0 = (pp, pp, pv, pv)
        v = val_nll(val, FixedR(s), params(q, p0))
        log.append({"stage": 2, "p0_std": list(p0), "val_nll": v})
        if v < best2[0]:
            best2 = (v, p0)
    p0 = best2[1]
    # étape 3 : B (sigma0, gain) avec Q, P0 figés
    best3: tuple[float, Any] = (math.inf, None)
    for s0, g in itertools.product((1.5, 2.0, 3.0, 4.0), (0.0, 1.0, 2.0, 4.0)):
        v = val_nll(val, ConfidenceR(s0, g), params(q, p0))
        log.append({"stage": 3, "sigma0": s0, "gain": g, "val_nll": v})
        if v < best3[0]:
            best3 = (v, (s0, g))
    return {"q": q, "p0_std": list(p0), "fixed": {"sigma_px": s},
            "confidence": {"sigma_px": best3[1][0], "gain": best3[1][1]},
            "val_nll": {"fixed": best2[0], "confidence": best3[0]}}


def run_pipeline(out_dir: Path, tuned_path: Path,
                 train_features: tuple[str, ...] | None = None) -> dict[str, Any]:
    train = make_scenes(TRAIN_SEEDS)
    val = make_scenes(VAL_SEEDS)
    log: list[dict[str, Any]] = []
    tuned = tune(val, log)
    names = train_features or TrainConfig().features
    tr_d = [from_simulation(o, names) for o in train]
    va_d = [from_simulation(o, names) for o in val]
    infos = {}
    for seed in SEEDS:
        infos[seed] = train_model(tr_d, va_d, TrainConfig(seed=seed, features=names), out_dir)
    ck_hashes = {f"model_seed{s}.pt": sha256_file(out_dir / f"model_seed{s}.pt") for s in SEEDS}
    result = {
        "tuned": tuned, "checkpoint_sha256": ck_hashes, "train_seeds": list(TRAIN_SEEDS),
        "val_seeds": list(VAL_SEEDS), "scenarios": SCENARIOS,
        "degraded_score_threshold": DEGRADED_SCORE_THRESHOLD,
        "learned_val_nll_detection": {str(s): infos[s]["best_val_nll"] for s in SEEDS},
    }
    atomic_write_text(out_dir / "tuning_log.json", json.dumps(log, indent=1))
    result["config_hash"] = config_hash(result)
    atomic_write_text(out_dir / "pipeline_result.json", canonical_json(result))
    cfg = {
        "tracker": {"kalman": {"q": tuned["q"], "p0_std": tuned["p0_std"]}, "max_gap": 5},
        "fixed": tuned["fixed"], "confidence": tuned["confidence"],
        "degraded_score_threshold": DEGRADED_SCORE_THRESHOLD,
        "learned_checkpoints": {str(s): str(out_dir / f"model_seed{s}.pt") for s in SEEDS},
        "checkpoint_sha256": ck_hashes,
    }
    tuned_path.parent.mkdir(parents=True, exist_ok=True)
    tuned_path.write_text(yaml.safe_dump(cfg, sort_keys=True), encoding="utf-8")
    return result


ABLATIONS: dict[str, tuple[str, ...]] = {
    "noimage": ("score", "w_rel", "h_rel", "u_rel", "v_rel"),  # sans netteté/luminosité
    "noscore": ("w_rel", "h_rel", "u_rel", "v_rel", "sharpness", "brightness"),  # sans confiance
    "const": (),  # R appris constant sans caractéristiques
}


def train_ablations(root: Path) -> dict[str, dict[str, str]]:
    """Mêmes données train/val et mêmes graines que le modèle principal."""
    train = make_scenes(TRAIN_SEEDS)
    val = make_scenes(VAL_SEEDS)
    hashes: dict[str, dict[str, str]] = {}
    for name, feats in ABLATIONS.items():
        d = root / f"ablation_{name}"
        tr = [from_simulation(o, feats) for o in train]
        va = [from_simulation(o, feats) for o in val]
        for s in SEEDS:
            train_model(tr, va, TrainConfig(seed=s, features=feats), d)
        hashes[name] = {f"model_seed{s}.pt": sha256_file(d / f"model_seed{s}.pt") for s in SEEDS}
    return hashes


def seal_protocol(models_root: Path, tuned_path: Path, protocol_path: Path) -> dict[str, Any]:
    """Écrit configs/protocol/experiments_v1.yaml (hashes figés). À commiter AVANT `evaluate`."""
    paths: dict[str, str] = {}
    main: dict[str, str] = {}
    abl: dict[str, str] = {}
    for s in SEEDS:
        p = models_root / "r_v1" / f"model_seed{s}.pt"
        paths[f"model_seed{s}.pt"] = str(p)
        main[f"model_seed{s}.pt"] = sha256_file(p)
    for name in ABLATIONS:
        for s in SEEDS:
            p = models_root / f"ablation_{name}" / f"model_seed{s}.pt"
            key = f"{name}/model_seed{s}.pt"
            paths[key] = str(p)
            abl[key] = sha256_file(p)
    proto = {
        "version": "v1-sim",
        "sealed_by": "voir git log de ce fichier",
        "sim": {"test_seeds": list(SEEDS), "val_seeds": list(VAL_SEEDS), "train_seeds": list(TRAIN_SEEDS),
                "scenarios": SCENARIOS},
        "tuned_config": str(tuned_path), "tuned_config_sha256": sha256_file(tuned_path),
        "checkpoint_paths": paths, "checkpoint_sha256": main, "ablation_checkpoint_sha256": abl,
        "thresholds": {"gain_min": 0.05, "gap_min_pp": 2.0, "miss_max_pp": 2.0, "min_units": 5,
                       "bootstrap_B": 10000, "bootstrap_seed": 20261202},
        "h2_primary_scenario": "hetero",
        "h3": "IDF1 et ID switches du mode online (HOTA non implémenté, écart consigné)",
    }
    protocol_path.parent.mkdir(parents=True, exist_ok=True)
    protocol_path.write_text(yaml.safe_dump(proto, sort_keys=True), encoding="utf-8")
    return proto
