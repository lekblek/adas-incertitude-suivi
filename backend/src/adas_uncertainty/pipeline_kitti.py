"""Pipeline réel KITTI (phase 06/07/08/09 sur données réelles), split v2.

Ordre imposé : (1) `train_kitti` : appariement, seuil « dégradé » (percentile des scores appariés de
VALIDATION), réglage Q/R sur validation, MLP sur train ; (2) `seal_kitti` : hashes dans le protocole,
à COMMITER ; (3) `evaluate_kitti --split test --confirm-sealed` : une seule fois ; (4) `analyze_kitti`.
Aucune séquence de test n'est lue avant l'étape 3 (garde-fou : `load_outputs` refuse « test » hors évaluation).
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

import numpy as np
import torch
import yaml

from adas_uncertainty.common import atomic_write_text, canonical_json, config_hash, sha256_file
from adas_uncertainty.data.kitti import load_sequence
from adas_uncertainty.detector.cache import load_cache
from adas_uncertainty.evaluation.basic import evaluate_locked
from adas_uncertainty.evaluation.matching import RealOutput, build_real_output
from adas_uncertainty.evaluation.protocol_eval import (
    SUBSETS,
    ProtocolError,
    _git_clean,
    _verify,
    build_methods,
)
from adas_uncertainty.evaluation.tracking import online_metrics
from adas_uncertainty.experiments import git_sha, tracker_params
from adas_uncertainty.learning.dataset import from_real
from adas_uncertainty.learning.train import TrainConfig, train_model
from adas_uncertainty.pipeline_sim import ABLATIONS, tune
from adas_uncertainty.tracking.engine import run_tracker

KITTI_ROOT = Path("data/raw/kitti/training")
DET_ROOT = Path("data/processed/detections/kitti")
SPLIT_FILE = Path("configs/protocol/splits_v2.json")
SCORE_PERCENTILE = 25.0  # seuil « dégradé » = 25e percentile des scores de détections appariées (validation)
SEEDS = (11, 23, 37, 53, 71)
MIN_DEGRADED_TRAJECTORIES = 30
MIN_TEST_SEQUENCES = 5


def _split() -> dict[str, list[str]]:
    return json.loads(SPLIT_FILE.read_text(encoding="utf-8"))["split"]


def load_outputs(part: str, allow_test: bool = False) -> list[RealOutput]:
    if part == "test" and not allow_test:
        raise ProtocolError("lecture du split test réservée à evaluate_kitti")
    outs = []
    for sid in _split()[part]:
        scene, _ = load_cache(DET_ROOT / sid)
        outs.append(build_real_output(scene, load_sequence(KITTI_ROOT, sid)))
    return outs


def degraded_threshold(val: list[RealOutput]) -> float:
    sc = [d.score for o in val for t, fr in enumerate(o.scene.detections) for d in fr
          if o.ground_truth.oracle_assoc[t][d.detection_id] >= 0]
    return round(float(np.percentile(sc, SCORE_PERCENTILE)), 3)


def train_kitti(models_root: Path, tuned_path: Path) -> dict[str, Any]:
    tr = load_outputs("train")
    va = load_outputs("validation")
    thr = degraded_threshold(va)
    log: list[dict[str, Any]] = []
    tuned = tune(va, log)  # type: ignore[arg-type]
    main_dir = models_root / "kitti_v1"
    names = TrainConfig().features
    infos = {}
    for fam, feats, d in [("main", names, main_dir)] + [
            (n, f, models_root / f"kitti_ablation_{n}") for n, f in ABLATIONS.items()]:
        trd = [from_real(o, feats) for o in tr]
        vad = [from_real(o, feats) for o in va]
        for s in SEEDS:
            info = train_model(trd, vad, TrainConfig(seed=s, features=feats), d)
            if fam == "main":
                infos[s] = info["best_val_nll"]
    cfg = {
        "tracker": {"kalman": {"q": tuned["q"], "p0_std": tuned["p0_std"]}, "max_gap": 5},
        "fixed": tuned["fixed"], "confidence": tuned["confidence"],
        "degraded_score_threshold": thr, "degraded_rule": f"occlusion KITTI >= 2 OU score < p{SCORE_PERCENTILE:g} validation",
        "learned_checkpoints": {str(s): str(main_dir / f"model_seed{s}.pt") for s in SEEDS},
        "checkpoint_sha256": {f"model_seed{s}.pt": sha256_file(main_dir / f"model_seed{s}.pt") for s in SEEDS},
    }
    tuned_path.parent.mkdir(parents=True, exist_ok=True)
    tuned_path.write_text(yaml.safe_dump(cfg, sort_keys=True), encoding="utf-8")
    res = {"tuned": tuned, "degraded_score_threshold": thr, "learned_val_nll_detection": {str(k): v for k, v in infos.items()},
           "n_train_boxes": int(sum(len(from_real(o, names).X) for o in tr)),
           "n_val_boxes": int(sum(len(from_real(o, names).X) for o in va)),
           "train_sequences": _split()["train"], "validation_sequences": _split()["validation"]}
    atomic_write_text(main_dir / "tuning_log.json", json.dumps(log, indent=1))
    atomic_write_text(main_dir / "pipeline_result.json", canonical_json(res))
    return res


def seal_kitti(models_root: Path, tuned_path: Path, protocol_path: Path) -> dict[str, Any]:
    paths: dict[str, str] = {}
    main: dict[str, str] = {}
    abl: dict[str, str] = {}
    for s in SEEDS:
        p = models_root / "kitti_v1" / f"model_seed{s}.pt"
        paths[f"model_seed{s}.pt"] = str(p)
        main[f"model_seed{s}.pt"] = sha256_file(p)
    for n in ABLATIONS:
        for s in SEEDS:
            p = models_root / f"kitti_ablation_{n}" / f"model_seed{s}.pt"
            paths[f"{n}/model_seed{s}.pt"] = str(p)
            abl[f"{n}/model_seed{s}.pt"] = sha256_file(p)
    det_hashes = {}
    for part, ids in _split().items():
        if part.startswith("unused"):
            continue
        for sid in ids:
            det_hashes[sid] = json.loads((DET_ROOT / sid / "manifest.json").read_text(encoding="utf-8"))["detections_sha256"]
    proto = {
        "version": "v1-kitti", "sealed_by": "voir git log de ce fichier",
        "split_file": str(SPLIT_FILE), "split_file_sha256": sha256_file(SPLIT_FILE),
        "detections_sha256": det_hashes,
        "tuned_config": str(tuned_path), "tuned_config_sha256": sha256_file(tuned_path),
        "checkpoint_paths": paths, "checkpoint_sha256": main, "ablation_checkpoint_sha256": abl,
        "thresholds": {"gain_min": 0.05, "gap_min_pp": 2.0, "miss_max_pp": 2.0, "min_units": MIN_TEST_SEQUENCES,
                       "min_degraded_trajectories": MIN_DEGRADED_TRAJECTORIES,
                       "bootstrap_B": 10000, "bootstrap_seed": 20261202},
        "h1_primary": "sous-ensemble degraded, unité = séquence de test, appris = moyenne des 5 graines",
        "degraded_trajectory": "trajectoire éligible avec au moins une image dégradée",
        "iou_match": 0.5, "h3": "IDF1 et ID switches en mode online (HOTA non implémenté)",
    }
    protocol_path.parent.mkdir(parents=True, exist_ok=True)
    protocol_path.write_text(yaml.safe_dump(proto, sort_keys=True), encoding="utf-8")
    return proto


def evaluate_kitti(protocol_path: Path, split: str, out_root: Path, confirm_sealed: bool = False,
                   check_git: bool = True) -> Path:
    proto = yaml.safe_load(protocol_path.read_text(encoding="utf-8"))
    if split not in ("validation", "test"):
        raise ProtocolError("split inconnu")
    if split == "test" and not confirm_sealed:
        raise ProtocolError("split test : confirmer le scellement avec --confirm-sealed")
    if check_git and not _git_clean(["configs"]):
        raise ProtocolError("configs/ contient des modifications non commitées : protocole non scellé")
    if sha256_file(SPLIT_FILE) != proto["split_file_sha256"]:
        raise ProtocolError("split modifié depuis le scellement")
    tuned_path = Path(proto["tuned_config"])
    tuned = _verify(proto, tuned_path)
    for sid, h in proto["detections_sha256"].items():
        m = json.loads((DET_ROOT / sid / "manifest.json").read_text(encoding="utf-8"))
        if m["detections_sha256"] != h:
            raise ProtocolError(f"cache de détections modifié : {sid}")
    outs = load_outputs(split, allow_test=True)
    params = tracker_params(tuned)
    thr = tuned["degraded_score_threshold"]
    methods = build_methods(proto, tuned)
    rows: list[dict[str, Any]] = []
    for o in outs:
        for prov, fam, mseed in methods.values():
            loc = run_tracker(o.scene, prov, params, "locked", o.ground_truth.oracle_assoc)
            met = evaluate_locked(o, loc, thr)  # type: ignore[arg-type]
            onl = online_metrics(o, run_tracker(o.scene, prov, params, "online"))  # type: ignore[arg-type]
            for sub in SUBSETS:
                rows.append({"scenario": o.scene.scene_id, "seed": 0, "method": fam, "model_seed": mseed,
                             "subset": sub, **met[sub],
                             **({f"online_{k}": v for k, v in onl.items()} if sub == "all" else {})})
    run_id = config_hash({"protocol": proto, "split": split, "tuned": tuned})[:16]
    run_dir = out_root / run_id
    cols = sorted({k for r in rows for k in r})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    atomic_write_text(run_dir / "raw.csv", buf.getvalue())
    manifest = {
        "run_id": run_id, "split": split, "protocol_version": proto["version"],
        "protocol_sha256": sha256_file(protocol_path), "split_file_sha256": proto["split_file_sha256"],
        "tuned_config_sha256": proto["tuned_config_sha256"], "git_sha": git_sha(),
        "sequences": [o.scene.scene_id for o in outs], "methods": sorted(methods), "n_rows": len(rows),
        "detections_sha256": {o.scene.scene_id: proto["detections_sha256"][o.scene.scene_id] for o in outs},
        "versions": {"numpy": np.__version__, "torch": torch.__version__}, "status": "succeeded",
        "note": "association locked = oracle de diagnostic (GT KITTI) ; online = sans GT à l'exécution",
    }
    atomic_write_text(run_dir / "manifest.json", json.dumps(manifest, indent=2, sort_keys=True))
    return run_dir
