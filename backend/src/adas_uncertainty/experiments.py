"""Exécution d'un run de simulation : mêmes observations pour toutes les méthodes."""
from __future__ import annotations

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
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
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


def run_on_scene(
    out: SimOutput, cfg: dict[str, Any]
) -> dict[str, dict[str, Any]]:
    """Retourne pour chaque méthode et mode : records + métriques (locked)."""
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


def run_from_config(config_path: Path, out_root: Path) -> Path:
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    sim_cfg = SimConfig.model_validate(
        yaml.safe_load(Path(cfg["simulation_config"]).read_text(encoding="utf-8"))
    )
    if "seed" in cfg:
        sim_cfg = sim_cfg.model_copy(update={"seed": cfg["seed"]})
    out = generate(sim_cfg)
    full = {"experiment": cfg, "simulation": sim_cfg.model_dump(mode="json")}
    run_id = config_hash(full)[:16]
    run_dir = out_root / run_id
    res = run_on_scene(out, cfg)
    obs_hash = observations_hash(out.scene)
    lines = []
    for m, e in res.items():
        for mode in ("locked", "online"):
            for r in e.get(mode, []):
                lines.append(canonical_json({"method": m, "mode": mode, **r.__dict__}))
    atomic_write_text(run_dir / "tracks.jsonl", "\n".join(lines) + "\n")
    metrics = {m: e["metrics_locked"] for m, e in res.items()}
    atomic_write_text(run_dir / "metrics.json", json.dumps(metrics, indent=2, sort_keys=True))
    atomic_write_text(run_dir / "config.json", canonical_json(full))
    manifest = {
        "run_id": run_id, "config_hash": config_hash(full), "git_sha": git_sha(),
        "observations_hash": obs_hash, "methods": list(res), "status": "succeeded",
        "versions": {"python": sys.version.split()[0], "numpy": np.__version__,
                     "platform": platform.platform()},
        "note": "Mode locked = oracle de diagnostic (GT utilisée pour l'association).",
    }
    atomic_write_text(run_dir / "manifest.json", json.dumps(manifest, indent=2, sort_keys=True))
    plot_run(out, res, run_dir / "trajectoire.png")
    return run_dir
