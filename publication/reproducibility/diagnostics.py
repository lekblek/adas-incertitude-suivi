"""Diagnostics complémentaires POST HOC (exploratoires), réalisés après les tests scellés, sans réglage.

1. Test de permutation exact par inversion de signes sur les différences appariées par unité (complément aux IC bootstrap,
   peu fiables pour n = 5 unités) : sim hétéroscédastique (toutes frames) et KITTI (dégradé et toutes frames).
2. Biais détection - GT sur les résidus d'ENTRAÎNEMENT KITTI (jamais le test) : un biais constant n'est pas corrigible par R.
3. Sources : exports déjà publiés dans paper/tables ; données d'entraînement seulement pour le point 2.
"""
from __future__ import annotations

import itertools
import json
from pathlib import Path

import numpy as np

from adas_uncertainty.evaluation.analysis import build_units, load_rows
from adas_uncertainty.learning.dataset import from_real
from adas_uncertainty.learning.train import TrainConfig
from adas_uncertainty.pipeline_kitti import load_outputs

METHODS = ["fixed", "confidence", "learned"]


def sign_flip(d: np.ndarray) -> dict[str, float]:
    n = d.size
    obs = float(d.mean())
    means = np.array([np.mean(d * np.array(s)) for s in itertools.product((-1, 1), repeat=n)])
    return {"n_units": n, "mean_diff": obs, "p_one_sided_better": float(np.mean(means >= obs)),
            "p_two_sided": float(np.mean(np.abs(means) >= abs(obs))), "min_attainable_two_sided": 2 / 2**n}


def block(run_dir: Path, subset: str, scen: list[str] | None) -> dict:
    rows = load_rows(run_dir)
    u, keys = build_units(rows, METHODS, subset, scen)
    out = {"units": [k[0] if isinstance(k, tuple) else k for k in keys]}
    for b in ("fixed", "confidence"):
        out[f"err_vs_{b}"] = sign_flip(u.err[b] - u.err["learned"])  # > 0 : l'appris est meilleur
        out[f"gap_vs_{b}"] = sign_flip(u.gap[b] - u.gap["learned"])
    return out


def main() -> None:
    res: dict = {"note": "post hoc, exploratoire ; différences = baseline - appris (positif = appris meilleur)"}
    res["sim_hetero_all"] = block(Path("results/runs/6c1c41e33bf46acb"), "all", ["hetero"])
    res["kitti_degraded"] = block(Path("results/runs/e7ff2fb0c26c32e2"), "degraded", None)
    res["kitti_all"] = block(Path("results/runs/e7ff2fb0c26c32e2"), "all", None)
    names = TrainConfig().features
    tr = [from_real(o, names) for o in load_outputs("train")]
    E = np.concatenate([s.E for s in tr])
    res["kitti_train_residuals_px"] = {
        "n": int(len(E)), "mean_u": float(E[:, 0].mean()), "mean_v": float(E[:, 1].mean()),
        "std_u": float(E[:, 0].std()), "std_v": float(E[:, 1].std()),
        "rms_total": float(np.sqrt((E**2).sum(1).mean())),
        "rms_after_removing_mean": float(np.sqrt(((E - E.mean(0)) ** 2).sum(1).mean())),
        "median_abs_u": float(np.median(np.abs(E[:, 0]))), "median_abs_v": float(np.median(np.abs(E[:, 1])))}
    out = Path("publication/tables/diagnostics.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=1)[:3500])


if __name__ == "__main__":
    main()
