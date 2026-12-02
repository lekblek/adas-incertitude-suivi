"""Exécution d'un run de simulation : mêmes observations pour toutes les méthodes.

Le moteur est pur Python (aucune dépendance HTTP) : la CLI et l'API l'appellent tous deux.
"""
from __future__ import annotations

import csv
import io
import json
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from adas_uncertainty.common import atomic_write_text, canonical_json, config_hash
from adas_uncertainty.evaluation.basic import evaluate_locked
from adas_uncertainty.sim.generator import generate, observations_hash
from adas_uncertainty.sim.models import SimConfig, SimOutput
from adas_uncertainty.tracking.engine import TrackerParams, TrackRecord, run_tracker
from adas_uncertainty.tracking.kalman import CHI2_2_95, KalmanParams
from adas_uncertainty.tracking.providers import ConfidenceR, FixedR, RProvider


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:  # noqa: BLE001 - dépôt absent : on le consigne
        return "unknown"


def build_providers(cfg: dict[str, Any]) -> dict[str, RProvider]:
    provs: dict[str, RProvider] = {}
    for name in cfg["methods"]:
        if name == "fixed":
            provs[name] = FixedR(**cfg.get("fixed", {}))
        elif name == "confidence":
            provs[name] = ConfidenceR(**cfg.get("confidence", {}))
        elif name == "learned":
            from adas_uncertainty.learning.infer import LearnedR

            provs[name] = LearnedR.load(Path(cfg["learned"]["checkpoint"]))
        else:
            raise ValueError(f"méthode inconnue : {name}")
    return provs


def tracker_params(cfg: dict[str, Any]) -> TrackerParams:
    t = cfg.get("tracker", {})
    kp = KalmanParams(**{k: (tuple(v) if k == "p0_std" else v) for k, v in t.get("kalman", {}).items()})
    rest = {k: v for k, v in t.items() if k != "kalman"}
    return TrackerParams(kalman=kp, **rest)


def run_on_scene(out: SimOutput, cfg: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Pour chaque méthode : records locked/online + métriques locked."""
    params = tracker_params(cfg)
    thr = cfg.get("degraded_score_threshold", 0.0)
    res: dict[str, dict[str, Any]] = {}
    for name, prov in build_providers(cfg).items():
        locked = run_tracker(out.scene, prov, params, "locked", out.ground_truth.oracle_assoc)
        entry: dict[str, Any] = {"locked": locked, "metrics_locked": evaluate_locked(out, locked, thr)}
        if cfg.get("run_online", True):
            entry["online"] = run_tracker(out.scene, prov, params, "online")
        res[name] = entry
    return res


def plot_run(out: SimOutput, res: dict[str, dict[str, Any]], path: Path, ped: int = 0) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Ellipse

    methods = list(res)
    fig, axes = plt.subplots(1, len(methods), figsize=(5 * len(methods), 3.6), squeeze=False)
    st = out.states_array()
    for ax, m in zip(axes[0], methods, strict=True):
        ax.plot(st[ped, :, 0], st[ped, :, 1], "k-", lw=1, label="GT (px)")
        recs: list[TrackRecord] = [r for r in res[m]["locked"] if r.track_id == ped]
        ax.plot([r.x[0] for r in recs], [r.x[1] for r in recs], "b.-", ms=3, lw=0.8, label="estimation")
        for r in recs[::3]:
            P = np.array(r.P)[:2, :2]
            w, V = np.linalg.eigh(P)
            ang = np.degrees(np.arctan2(V[1, 1], V[0, 1]))
            k = np.sqrt(CHI2_2_95)
            ax.add_patch(Ellipse(r.x[:2], 2 * k * np.sqrt(w[1]), 2 * k * np.sqrt(w[0]), angle=ang,
                                 fill=False, ec="tab:orange", lw=0.7,
                                 ls="-" if r.mode == "update" else "--"))
        ax.invert_yaxis()
        ax.set_aspect("equal")
        ax.set_xlabel("u (px)")
        ax.set_ylabel("v (px)")
        ax.set_title(f"{m} (assoc. verrouillées, ellipse 95 % du modèle)", fontsize=8)
        ax.legend(fontsize=6)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)


METRIC_COLS = ["n_tracks", "n_eligible_frames", "n_pred_frames", "n_miss_frames", "miss_rate",
               "mean_l2", "rmse", "cov95", "coverage_gap_pp", "nll", "vel_rmse", "mean_l2_penalized"]


def metrics_csv(metrics: dict[str, dict[str, dict[str, dict[str, float]]]]) -> str:
    """metrics[scene][method][subset] -> CSV long avec dénominateurs."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["scene_id", "method", "subset", *METRIC_COLS])
    for sc, by_m in sorted(metrics.items()):
        for m, by_s in sorted(by_m.items()):
            for s, vals in sorted(by_s.items()):
                w.writerow([sc, m, s, *[vals.get(c, "") for c in METRIC_COLS]])
    return buf.getvalue()


def execute(outs: list[SimOutput], exp: dict[str, Any], sim_cfgs: list[dict[str, Any]],
            out_root: Path) -> Path:
    """Exécute et persiste un run. run_id = hash(config complète) : idempotent."""
    full = {"experiment": exp, "simulations": sim_cfgs}
    run_id = config_hash(full)[:16]
    run_dir = out_root / run_id
    all_metrics: dict[str, Any] = {}
    lines: list[str] = []
    obs_hashes: dict[str, str] = {}
    first_res: dict[str, dict[str, Any]] | None = None
    for out in outs:
        res = run_on_scene(out, exp)
        first_res = first_res or res
        obs_hashes[out.scene.scene_id] = observations_hash(out.scene)
        all_metrics[out.scene.scene_id] = {m: e["metrics_locked"] for m, e in res.items()}
        for m, e in res.items():
            for mode in ("locked", "online"):
                for r in e.get(mode, []):
                    lines.append(canonical_json(
                        {"scene_id": out.scene.scene_id, "method": m, "association": mode, **r.__dict__}))
    atomic_write_text(run_dir / "tracks.jsonl", "\n".join(lines) + "\n")
    atomic_write_text(run_dir / "metrics.json", json.dumps(all_metrics, indent=2, sort_keys=True))
    atomic_write_text(run_dir / "metrics.csv", metrics_csv(all_metrics))
    atomic_write_text(run_dir / "config.json", canonical_json(full))
    atomic_write_text(run_dir / "warnings.json", json.dumps(
        ["Mode locked = oracle de diagnostic (GT utilisée pour l'association), "
         + "ne pas le présenter comme performance opérationnelle."]))
    atomic_write_text(run_dir / "README-results.md",
                      "# Résultats\n\nPositions en pixels (centres de boîtes), vitesses en px/s. "
                      "Voir manifest.json et warnings.json.\n")
    manifest = {
        "run_id": run_id, "config_hash": config_hash(full), "git_sha": git_sha(),
        "observations_hash": obs_hashes, "methods": list(exp["methods"]), "status": "succeeded",
        "versions": {"python": sys.version.split()[0], "numpy": np.__version__,
                     "platform": platform.platform()},
    }
    atomic_write_text(run_dir / "manifest.json", json.dumps(manifest, indent=2, sort_keys=True))
    if first_res is not None:
        plot_run(outs[0], first_res, run_dir / "trajectoire.png")
    return run_dir


def run_from_config(config_path: Path, out_root: Path) -> Path:
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    sim_cfg = SimConfig.model_validate(
        yaml.safe_load(Path(cfg["simulation_config"]).read_text(encoding="utf-8"))
    )
    if "seed" in cfg:
        sim_cfg = sim_cfg.model_copy(update={"seed": cfg["seed"]})
    return execute([generate(sim_cfg)], cfg, [sim_cfg.model_dump(mode="json")], out_root)
