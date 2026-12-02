"""Analyse des extensions (E1 simulation 60 graines, E3 KITTI corrigé) : règle H2/H1 + TOST. Aucun réglage."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from adas_uncertainty.common import atomic_write_text, sha256_file

from .analysis import build_units, load_rows, mean_table
from .equivalence import equivalence_vs_baselines
from .statistics import decide

METHODS = ["fixed", "confidence", "learned"]
BASE = ("fixed", "confidence")


def analyze_ext(run_dir: Path, out_json: Path, scenarios: list[str] | None = None) -> dict[str, Any]:
    rows = load_rows(run_dir)
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    res: dict[str, Any] = {"run_id": manifest["run_id"], "split": manifest["split"],
                           "protocol_version": manifest["protocol_version"],
                           "raw_csv_sha256": sha256_file(run_dir / "raw.csv")}
    for sub in ("all", "degraded"):
        units, keys = build_units(rows, METHODS, sub, scenarios)
        if units is None:
            continue
        d = decide(units, "learned", BASE)
        d.pop("individual", None)
        d.pop("loo_err_diff_px", None)
        res[sub] = {"decision": d, "n_units": len(keys),
                    "equivalence": equivalence_vs_baselines(units.err, units.gap),
                    "means": mean_table(rows, METHODS, sub)}
    atomic_write_text(out_json, json.dumps(res, indent=2, sort_keys=True, default=str))
    return res
