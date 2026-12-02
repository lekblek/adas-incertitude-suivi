"""Analyse H1 sur KITTI (unité = séquence de test). Aucun réglage ici ; règles du protocole scellé."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from adas_uncertainty.common import atomic_write_text, sha256_file

from .analysis import BASE, build_units, h3_online, load_rows, mean_table, seed_dispersion
from .statistics import decide

METHODS = ["fixed", "confidence", "learned"]


def _n_tracks(rows: list[dict[str, Any]], subset: str) -> dict[str, float]:
    return {r["scenario"]: float(r["n_tracks"]) for r in rows
            if r["method"] == "fixed" and r["subset"] == subset}


def per_sequence_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for sub in ("all", "degraded", "normal"):
        for sid in sorted({r["scenario"] for r in rows}):
            for m in METHODS + ["abl_const", "abl_noimage", "abl_noscore"]:
                sel = [r for r in rows if r["scenario"] == sid and r["method"] == m and r["subset"] == sub]
                if not sel:
                    continue
                def avg(k: str, sel: list[dict[str, Any]] = sel) -> float:
                    v = [float(r[k]) for r in sel if r.get(k, "") != "" and not np.isnan(float(r[k]))]
                    return float(np.mean(v)) if v else float("nan")
                out.append({"sequence": sid, "method": m, "subset": sub,
                            "n_tracks": sel[0]["n_tracks"], "n_eligible_frames": sel[0]["n_eligible_frames"],
                            "n_miss_frames": sel[0]["n_miss_frames"], "mean_l2_px": avg("mean_l2"),
                            "cov95": avg("cov95"), "coverage_gap_pp": avg("coverage_gap_pp"),
                            "miss_rate": avg("miss_rate")})
    return out


def analyze_kitti(run_dir: Path, protocol_path: Path, paper_dir: Path) -> dict[str, Any]:
    proto = yaml.safe_load(protocol_path.read_text(encoding="utf-8"))
    min_deg = int(proto["thresholds"]["min_degraded_trajectories"])
    rows = load_rows(run_dir)
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    ntr = {s: _n_tracks(rows, s) for s in ("all", "degraded", "normal")}
    n_seq = len(manifest["sequences"])
    decisions: dict[str, Any] = {}
    for sub, exploratory in (("degraded", False), ("all", True)):
        units, keys = build_units(rows, METHODS, sub, None)
        if units is None:
            decisions[sub] = {"decision": "insuffisante", "reason": "aucune unité", "exploratory": exploratory}
            continue
        d = decide(units, "learned", BASE)
        d["units"] = [k[0] for k in keys]
        d["exploratory"] = exploratory
        d["n_degraded_trajectories"] = int(sum(ntr["degraded"].values()))
        if not exploratory:
            if n_seq < int(proto["thresholds"]["min_units"]):
                d.update(decision="insuffisante", reason="moins de 5 séquences de test")
            elif d["n_degraded_trajectories"] < min_deg:
                d.update(decision="insuffisante",
                         reason=f"{d['n_degraded_trajectories']} trajectoires dégradées < {min_deg} requises")
        decisions[sub] = d
    res = {"run_id": manifest["run_id"], "split": manifest["split"], "unit": "séquence KITTI de test",
           "n_sequences": n_seq, "decisions": decisions,
           "n_tracks": ntr, "means_all": mean_table(rows, METHODS, "all"),
           "means_degraded": mean_table(rows, METHODS, "degraded"),
           "h3_online": h3_online(rows), "protocol_sha256": sha256_file(protocol_path),
           "raw_csv_sha256": sha256_file(run_dir / "raw.csv")}
    try:
        res["learned_seed_dispersion"] = {sid: seed_dispersion(rows, sid) for sid in manifest["sequences"]}
    except Exception:  # noqa: BLE001
        res["learned_seed_dispersion"] = {}
    tdir = paper_dir / "tables"
    tdir.mkdir(parents=True, exist_ok=True)
    rid = manifest["run_id"]
    atomic_write_text(tdir / f"kitti_test_analysis_{rid}.json", json.dumps(res, indent=2, sort_keys=True, default=str))
    atomic_write_text(tdir / f"kitti_test_raw_{rid}.csv", (run_dir / "raw.csv").read_text(encoding="utf-8"))
    tab = per_sequence_table(rows)
    with open(tdir / f"kitti_test_per_sequence_{rid}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(tab[0]))
        w.writeheader()
        w.writerows(tab)
    return res
