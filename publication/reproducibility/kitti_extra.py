"""Analyses KITTI complémentaires (exploratoires, post hoc) : dépendance à une séquence, dispersion des graines, ablations.

Lit paper/tables/kitti_test_raw_*.csv ; écrit publication/tables/kitti_extra.json. Aucun réentraînement.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from pubdata import KITTI_RUN, ROOT, T, _csv, per_unit

rows = _csv(T / f"kitti_test_raw_{KITTI_RUN}.csv")
out: dict = {}
for sub in ("degraded", "all"):
    e = per_unit(rows, None, sub, "mean_l2")
    units = sorted(e["fixed"])
    res = {}
    for drop in [None, *units]:
        u = [x for x in units if x != drop]
        m = {k: float(np.mean([e[k][x] for x in u])) for k in ("fixed", "confidence", "learned")}
        res[drop or "none"] = {"learned_minus_fixed": m["learned"] - m["fixed"],
                               "learned_minus_confidence": m["learned"] - m["confidence"], "n_units": len(u)}
    out[f"leave_one_out_{sub}"] = res
    # ablations : moyenne sur les unités
    abl = {}
    for meth in ("abl_const", "abl_noimage", "abl_noscore"):
        ra = [dict(r) for r in rows if r["method"] == meth]
        eu = per_unit([{**r, "method": "learned"} for r in ra], None, sub, "mean_l2")["learned"]
        abl[meth] = float(np.mean(list(eu.values())))
    out[f"ablations_{sub}"] = abl
# dispersion des graines pour 0010 (dégradé)
v = [float(r["mean_l2"]) for r in rows if r["method"] == "learned" and r["subset"] == "degraded" and r["scenario"] == "0010"]
out["seed_sd_0010_degraded"] = float(np.std(v, ddof=1))
out["seed_values_0010_degraded"] = v
(ROOT / "publication/tables/kitti_extra.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1)[:1500])
