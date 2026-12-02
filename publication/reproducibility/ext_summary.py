"""Synthèse des extensions E1–E3 : TOST sur les runs scellés, valeurs de E1 et E3, leave-one-out E3.

Lit paper/tables, results/runs_ext (runs E1/E3), publication/tables/e*_analysis.json.
Écrit publication/tables/ext_values.json et copie les CSV bruts des extensions dans publication/tables/.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend/src"))
sys.path.insert(0, str(ROOT / "publication/scripts"))
from adas_uncertainty.evaluation.equivalence import equivalence_vs_baselines
from pubdata import _csv, per_unit

PUB = ROOT / "publication/tables"
E1_RUN, E3_VAL, E3_TEST = "1802cf86ead2c3ee", "0bc6a9a11e42e972", "0542210cf7bc6b97"
T = ROOT / "paper/tables"
M3 = ("fixed", "confidence", "learned")


def units(rows: list[dict], scen: str | None, sub: str) -> tuple[dict, dict]:
    e = per_unit(rows, scen, sub, "mean_l2")
    g = per_unit(rows, scen, sub, "coverage_gap_pp")
    keys = sorted(set.intersection(*[set(e[m]) for m in M3]))
    return ({m: np.array([e[m][k] for k in keys]) for m in M3}, {m: np.array([g[m][k] for k in keys]) for m in M3})


def main() -> None:
    out: dict = {}
    # TOST sur les runs scellés (n = 5)
    sim = _csv(T / "sim_test_raw_6c1c41e33bf46acb.csv")
    kit = _csv(T / "kitti_test_raw_e7ff2fb0c26c32e2.csv")
    out["tost_sealed_sim_hetero_all"] = equivalence_vs_baselines(*units(sim, "hetero", "all"))
    out["tost_sealed_kitti_degraded"] = equivalence_vs_baselines(*units(kit, None, "degraded"))
    out["tost_sealed_kitti_all"] = equivalence_vs_baselines(*units(kit, None, "all"))
    # E1 / E3
    out["e1"] = json.loads((PUB / "e1_sim_ext_analysis.json").read_text(encoding="utf-8"))
    out["e3_test"] = json.loads((PUB / "e3_kitti_bc_test_analysis.json").read_text(encoding="utf-8"))
    out["e3_validation"] = json.loads((PUB / "e3_kitti_bc_validation_analysis.json").read_text(encoding="utf-8"))
    e3 = _csv(ROOT / f"results/runs_ext/{E3_TEST}/raw.csv")
    e3v = _csv(ROOT / f"results/runs_ext/{E3_VAL}/raw.csv")
    loo = {}
    for sub in ("degraded", "all"):
        e, _ = units(e3, None, sub)
        ids = sorted({r["scenario"] for r in e3})
        res = {}
        for i, sid in enumerate([None, *ids]):
            keep = [j for j in range(len(ids)) if sid is None or ids[j] != sid]
            m = {k: float(e[k][keep].mean()) for k in M3}
            res[sid or "none"] = {"learned_minus_fixed": m["learned"] - m["fixed"],
                                  "learned_minus_confidence": m["learned"] - m["confidence"]}
        loo[sub] = res
    out["e3_loo"] = loo
    # moyennes de validation corrigée (diagnostic)
    for name, rows in (("e3_val_means", e3v), ("e3_test_means", e3)):
        out[name] = {sub: {m: float(np.mean(list(per_unit(rows, None, sub, "mean_l2")[m].values()))) for m in M3}
                     for sub in ("all", "degraded")}
    out["e3_test_gap"] = {sub: {m: float(np.mean(list(per_unit(e3, None, sub, "coverage_gap_pp")[m].values())))
                                for m in M3} for sub in ("all", "degraded")}
    out["e3_n_deg_traj"] = int(sum({r["scenario"]: float(r["n_tracks"]) for r in e3
                                    if r["method"] == "fixed" and r["subset"] == "degraded"}.values()))
    out["e3_pipeline"] = json.loads((ROOT / "results/models/kitti_bc/pipeline_result.json").read_text(encoding="utf-8"))
    out["e3_tuned"] = yaml.safe_load((ROOT / "configs/tracking/tuned_kitti_bc_v1.yaml").read_text(encoding="utf-8"))
    (PUB / "ext_values.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    for src, dst in ((ROOT / f"results/runs_ext/{E1_RUN}/raw.csv", "e1_sim_ext_raw.csv"),
                     (ROOT / f"results/runs_ext/{E3_TEST}/raw.csv", "e3_kitti_bc_test_raw.csv"),
                     (ROOT / f"results/runs_ext/{E3_VAL}/raw.csv", "e3_kitti_bc_validation_raw.csv")):
        shutil.copy2(src, PUB / dst)
    for k in ("tost_sealed_sim_hetero_all", "tost_sealed_kitti_degraded"):
        for b in ("fixed", "confidence"):
            e = out[k][b]["error"]
            print(k, b, e["verdict"], round(e["mean_diff"], 3), [round(x, 3) for x in e["ci90"]], round(e["margin"], 3))
    print("loo e3 degraded 0010:", out["e3_loo"]["degraded"].get("0010"))
    print(out["e3_test_means"], out["e3_test_gap"], out["e3_n_deg_traj"])


if __name__ == "__main__":
    main()
