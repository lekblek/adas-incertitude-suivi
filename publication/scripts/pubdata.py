"""Charge TOUS les nombres de la publication depuis les exports (aucune valeur saisie à la main).

Les manuscrits contiennent des marqueurs {{clé}} remplacés ici, par langue (virgule décimale en français).
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / "paper" / "tables"
SIM_RUN, KITTI_RUN = "6c1c41e33bf46acb", "e7ff2fb0c26c32e2"
METHODS = ("fixed", "confidence", "learned")
LABELS = {"fr": {"fixed": "R fixe", "confidence": "R confiance", "learned": "R appris"},
          "en": {"fixed": "Fixed R", "confidence": "Confidence R", "learned": "Learned R"}}


def fmt(x: float, nd: int = 2, lang: str = "fr", sign: bool = False) -> str:
    s = f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"
    s = s.replace("-", "−")
    return s.replace(".", ",") if lang == "fr" else s


def _csv(p: Path) -> list[dict]:
    return list(csv.DictReader(p.read_text(encoding="utf-8").splitlines()))


def load() -> dict:
    d: dict = {}
    d["sim_an"] = json.loads((T / f"sim_test_analysis_{SIM_RUN}.json").read_text(encoding="utf-8"))
    d["kitti_an"] = json.loads((T / f"kitti_test_analysis_{KITTI_RUN}.json").read_text(encoding="utf-8"))
    d["diag"] = json.loads((ROOT / "publication/tables/diagnostics.json").read_text(encoding="utf-8"))
    d["kx"] = json.loads((ROOT / "publication/tables/kitti_extra.json").read_text(encoding="utf-8"))
    d["ext"] = json.loads((ROOT / "publication/tables/ext_values.json").read_text(encoding="utf-8"))
    d["e1_raw"] = _csv(ROOT / "publication/tables/e1_sim_ext_raw.csv")
    d["e3_raw"] = _csv(ROOT / "publication/tables/e3_kitti_bc_test_raw.csv")
    d["e3v_raw"] = _csv(ROOT / "publication/tables/e3_kitti_bc_validation_raw.csv")
    d["sens"] = _csv(ROOT / "publication/tables/sensitivity_q.csv")
    d["sim_means_all"] = _csv(T / "test_means_all.csv")
    d["sim_means_deg"] = _csv(T / "test_means_degraded.csv")
    d["sim_abl"] = _csv(T / "test_ablations_hetero.csv")
    d["kitti_seq"] = _csv(T / f"kitti_test_per_sequence_{KITTI_RUN}.csv")
    d["sim_raw"] = _csv(T / f"sim_test_raw_{SIM_RUN}.csv")
    d["kitti_raw"] = _csv(T / f"kitti_test_raw_{KITTI_RUN}.csv")
    return d


def per_unit(rows: list[dict], scenario: str | None, subset: str, key: str) -> dict[str, dict[str, float]]:
    """méthode -> {unité: valeur} ; l'appris est la moyenne des 5 graines d'initialisation."""
    out: dict[str, dict[str, list[float]]] = {m: {} for m in METHODS}
    for r in rows:
        if r["subset"] != subset or r["method"] not in METHODS:
            continue
        if scenario and r["scenario"] != scenario:
            continue
        unit = f"{r['scenario']}-s{r['seed']}" if scenario else r["scenario"]
        v = r.get(key, "")
        if v not in ("", "nan"):
            out[r["method"]].setdefault(unit, []).append(float(v))
    return {m: {u: float(np.mean(v)) for u, v in out[m].items()} for m in METHODS}


def boot_ci(x: np.ndarray, b: int = 10000, seed: int = 20261202) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    m = x[rng.integers(0, x.size, size=(b, x.size))].mean(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    return float(lo), float(hi)
