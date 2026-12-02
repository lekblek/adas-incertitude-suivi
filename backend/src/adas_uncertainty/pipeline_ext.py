"""Extension E3 : correction du biais de boîte KITTI estimé sur l'ENTRAÎNEMENT seul (protocole figé avant exécution).

Le biais moyen (détection - GT) est estimé sur les résidus d'entraînement, puis chaque boîte détectée est translatée
de -biais pour TOUTES les méthodes avant appariement. Réglages et MLP refaits sur train/validation corrigés.
Le test KITTI a déjà été lu une fois : toute lecture ici est une seconde passe exploratoire.

Usage : python -m adas_uncertainty.pipeline_ext {train|seal|eval-validation|eval-test}
"""
from __future__ import annotations

import argparse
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
from adas_uncertainty.pipeline_kitti import (
    DET_ROOT,
    KITTI_ROOT,
    SEEDS,
    SPLIT_FILE,
    _split,
    degraded_threshold,
)
from adas_uncertainty.pipeline_sim import tune
from adas_uncertainty.sim.models import Scene
from adas_uncertainty.tracking.engine import run_tracker

MODELS = Path("results/models/kitti_bc")
TUNED = Path("configs/tracking/tuned_kitti_bc_v1.yaml")
PROTOCOL = Path("configs/protocol/experiments_kitti_bc_v1.yaml")


def shift_scene(scene: Scene, bias: tuple[float, float]) -> Scene:
    bu, bv = bias
    dets = [[d.model_copy(update={"bbox_xyxy_px": (d.bbox_xyxy_px[0] - bu, d.bbox_xyxy_px[1] - bv,
                                                   d.bbox_xyxy_px[2] - bu, d.bbox_xyxy_px[3] - bv)})
             for d in fr] for fr in scene.detections]
    return scene.model_copy(update={"detections": dets})


def load_outputs_bc(part: str, bias: tuple[float, float], allow_test: bool = False) -> list[RealOutput]:
    if part == "test" and not allow_test:
        raise ProtocolError("lecture du split test réservée à l'évaluation")
    outs = []
    for sid in _split()[part]:
        scene, _ = load_cache(DET_ROOT / sid)
        outs.append(build_real_output(shift_scene(scene, bias), load_sequence(KITTI_ROOT, sid)))
    return outs


def estimate_bias_train() -> tuple[float, float, int]:
    """Moyenne des résidus (détection - GT) sur l'ENTRAÎNEMENT non corrigé."""
    res = []
    for sid in _split()["train"]:
        scene, _ = load_cache(DET_ROOT / sid)
        o = build_real_output(scene, load_sequence(KITTI_ROOT, sid))
        res.append(from_real(o, TrainConfig().features).E)
    e = np.concatenate(res)
    return float(e[:, 0].mean()), float(e[:, 1].mean()), len(e)


def train_bc() -> dict[str, Any]:
    bu, bv, n = estimate_bias_train()
    bias = (round(bu, 4), round(bv, 4))
    tr, va = load_outputs_bc("train", bias), load_outputs_bc("validation", bias)
    thr = degraded_threshold(va)
    log: list[dict[str, Any]] = []
    tuned = tune(va, log)  # type: ignore[arg-type]
    names = TrainConfig().features
    trd, vad = [from_real(o, names) for o in tr], [from_real(o, names) for o in va]
    infos = {s: train_model(trd, vad, TrainConfig(seed=s, features=names), MODELS)["best_val_nll"] for s in SEEDS}
    cfg = {
        "tracker": {"kalman": {"q": tuned["q"], "p0_std": tuned["p0_std"]}, "max_gap": 5},
        "fixed": tuned["fixed"], "confidence": tuned["confidence"], "bias_px": list(bias),
        "degraded_score_threshold": thr,
        "learned_checkpoints": {str(s): str(MODELS / f"model_seed{s}.pt") for s in SEEDS},
        "checkpoint_sha256": {f"model_seed{s}.pt": sha256_file(MODELS / f"model_seed{s}.pt") for s in SEEDS},
    }
    TUNED.write_text(yaml.safe_dump(cfg, sort_keys=True), encoding="utf-8")
    res = {"bias_px": list(bias), "n_train_residuals": n, "tuned": tuned, "degraded_score_threshold": thr,
           "learned_val_nll_detection": {str(k): v for k, v in infos.items()}}
    atomic_write_text(MODELS / "tuning_log.json", json.dumps(log, indent=1))
    atomic_write_text(MODELS / "pipeline_result.json", canonical_json(res))
    return res


def seal_bc() -> dict[str, Any]:
    tuned = yaml.safe_load(TUNED.read_text(encoding="utf-8"))
    paths = {f"model_seed{s}.pt": str(MODELS / f"model_seed{s}.pt") for s in SEEDS}
    det = {}
    for part, ids in _split().items():
        if not part.startswith("unused"):
            for sid in ids:
                m = json.loads((DET_ROOT / sid / "manifest.json").read_text(encoding="utf-8"))
                det[sid] = m["detections_sha256"]
    proto = {
        "version": "v1-kitti-bc", "parent_protocol": "configs/protocol/experiments_kitti_v1.yaml",
        "split_file": str(SPLIT_FILE), "split_file_sha256": sha256_file(SPLIT_FILE), "detections_sha256": det,
        "bias_px": tuned["bias_px"], "tuned_config": str(TUNED), "tuned_config_sha256": sha256_file(TUNED),
        "checkpoint_paths": paths,
        "checkpoint_sha256": {k: sha256_file(Path(v)) for k, v in paths.items()},
        "ablation_checkpoint_sha256": {},
        "note": "E3 : seconde passe exploratoire sur le test (déjà lu une fois par le protocole v1-kitti).",
    }
    PROTOCOL.write_text(yaml.safe_dump(proto, sort_keys=True), encoding="utf-8")
    return proto


def evaluate_bc(split: str, out_root: Path = Path("results/runs_ext"), check_git: bool = True) -> Path:
    proto = yaml.safe_load(PROTOCOL.read_text(encoding="utf-8"))
    if check_git and not _git_clean(["configs"]):
        raise ProtocolError("configs/ contient des modifications non commitées : protocole non scellé")
    if sha256_file(SPLIT_FILE) != proto["split_file_sha256"]:
        raise ProtocolError("split modifié")
    tuned = _verify(proto, Path(proto["tuned_config"]))
    for sid, h in proto["detections_sha256"].items():
        m = json.loads((DET_ROOT / sid / "manifest.json").read_text(encoding="utf-8"))
        if m["detections_sha256"] != h:
            raise ProtocolError(f"cache de détections modifié : {sid}")
    outs = load_outputs_bc(split, tuple(proto["bias_px"]), allow_test=True)
    params, thr = tracker_params(tuned), tuned["degraded_score_threshold"]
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
    run_dir = out_root / config_hash({"protocol": proto, "split": split, "tuned": tuned})[:16]
    cols = sorted({k for r in rows for k in r})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    atomic_write_text(run_dir / "raw.csv", buf.getvalue())
    manifest = {"run_id": run_dir.name, "split": split, "protocol_version": proto["version"],
                "protocol_sha256": sha256_file(PROTOCOL), "git_sha": git_sha(),
                "sequences": [o.scene.scene_id for o in outs], "n_rows": len(rows),
                "versions": {"numpy": np.__version__, "torch": torch.__version__}, "status": "succeeded"}
    atomic_write_text(run_dir / "manifest.json", json.dumps(manifest, indent=2, sort_keys=True))
    return run_dir


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["train", "seal", "eval-validation", "eval-test"])
    a = ap.parse_args()
    if a.step == "train":
        print(json.dumps(train_bc(), indent=1)[:600])
    elif a.step == "seal":
        seal_bc()
        print("scellé ->", PROTOCOL, "(à commiter avant eval)")
    else:
        print("run:", evaluate_bc(a.step.split("-")[1]))


if __name__ == "__main__":
    main()
