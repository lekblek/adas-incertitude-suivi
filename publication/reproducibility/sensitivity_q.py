"""Analyse de sensibilité EXPLORATOIRE à Q (validation seulement ; jamais le test).

Question : l'absence d'avantage de R appris tient-elle à un Q très élevé (3000 / 30000, bord de grille) qui
rapprocherait le filtre de la mesure brute ? Pour chaque Q, les baselines sont ré-réglées sur la même
validation (grilles de pipeline_sim.tune, étapes 1b et 3) ; le MLP est inchangé (ses résidus ne dépendent pas de Q).
Les baselines sont donc réglées « dans l'échantillon », le MLP non : biais en faveur des baselines, à lire comme tel.
Sorties : publication/tables/sensitivity_q.csv
"""
from __future__ import annotations

import csv
import itertools
from pathlib import Path

import numpy as np
import yaml

from adas_uncertainty.evaluation.basic import evaluate_locked
from adas_uncertainty.learning.infer import LearnedR
from adas_uncertainty.pipeline_kitti import SEEDS, load_outputs
from adas_uncertainty.pipeline_sim import VAL_SEEDS
from adas_uncertainty.sim.generator import generate
from adas_uncertainty.sim.scenarios import presets
from adas_uncertainty.tracking.engine import TrackerParams, run_tracker
from adas_uncertainty.tracking.kalman import KalmanParams
from adas_uncertainty.tracking.providers import ConfidenceR, FixedR

QS = (3.0, 30.0, 300.0, 3000.0, 30000.0)
OUT = Path("publication/tables/sensitivity_q.csv")


def metrics(outs, prov, q, p0, thr):
    params = TrackerParams(kalman=KalmanParams(q=q, p0_std=tuple(p0)), max_gap=5)
    res = [evaluate_locked(o, run_tracker(o.scene, prov, params, "locked", o.ground_truth.oracle_assoc), thr)["all"]
           for o in outs]
    g = lambda k: float(np.nanmean([r[k] for r in res]))  # noqa: E731
    return {"err": g("mean_l2"), "gap": g("coverage_gap_pp"), "nll": g("nll")}


def run_domain(name, outs, thr, tuned, ckpt_dir):
    learned = [LearnedR.load(ckpt_dir / f"model_seed{s}.pt") for s in SEEDS]
    p0 = tuned["tracker"]["kalman"]["p0_std"]
    rows = []
    for q in QS:
        best_f = min(((metrics(outs, FixedR(s), q, p0, thr)["nll"], s) for s in (2.0, 3.0, 4.0, 6.0, 8.0, 12.0)))
        best_c = min(((metrics(outs, ConfidenceR(s0, g), q, p0, thr)["nll"], (s0, g))
                      for s0, g in itertools.product((1.5, 2.0, 3.0, 4.0, 6.0), (0.0, 1.0, 2.0, 4.0))))
        m = {"fixed": metrics(outs, FixedR(best_f[1]), q, p0, thr),
             "confidence": metrics(outs, ConfidenceR(*best_c[1]), q, p0, thr)}
        per = [metrics(outs, lr, q, p0, thr) for lr in learned]
        m["learned"] = {k: float(np.mean([p[k] for p in per])) for k in ("err", "gap", "nll")}
        for meth, v in m.items():
            rows.append({"domain": name, "q": q, "method": meth, **v,
                         "tuned": best_f[1] if meth == "fixed" else (best_c[1] if meth == "confidence" else "")})
    return rows


def main() -> None:
    rows = []
    # KITTI validation (3 séquences)
    tuned_k = yaml.safe_load(Path("configs/tracking/tuned_kitti_v1.yaml").read_text(encoding="utf-8"))
    rows += run_domain("kitti_validation", load_outputs("validation"), tuned_k["degraded_score_threshold"],
                       tuned_k, Path("results/models/kitti_v1"))
    # Simulation hétéroscédastique, graines de validation
    tuned_s = yaml.safe_load(Path("configs/tracking/tuned_v1.yaml").read_text(encoding="utf-8"))
    sim = [generate(presets(s)["hetero"]) for s in VAL_SEEDS]
    rows += run_domain("sim_hetero_validation", sim, tuned_s["degraded_score_threshold"], tuned_s,
                       Path("results/models/r_v1"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r["domain"], r["q"], r["method"], round(r["err"], 3), round(r["gap"], 2), round(r["nll"], 3))


if __name__ == "__main__":
    main()
