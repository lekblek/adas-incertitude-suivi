"""Analyse statistique et figures d'un run d'évaluation (phase 09). Aucun réglage ici.

Unité d'analyse = scène (scénario x graine de simulation). Score appris d'une scène = moyenne
sur les 5 graines d'initialisation du modèle. Décisions via ``statistics.decide``.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from adas_uncertainty.common import atomic_write_text, sha256_file

from .statistics import Units, decide

BASE = ("fixed", "confidence")
COLORS = {"fixed": "#4c78a8", "confidence": "#f58518", "learned": "#54a24b"}


def load_rows(run_dir: Path) -> list[dict[str, Any]]:
    with open(run_dir / "raw.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k, v in r.items():
            if k not in ("scenario", "method", "model_seed", "subset") and v != "":
                r[k] = float(v)
    return rows


def _score(rows: list[dict[str, Any]], method: str, subset: str, key: str,
           scenarios: list[str] | None = None) -> dict[tuple[str, int], float]:
    """Par scène : moyenne de ``key`` (sur les model_seeds si plusieurs lignes)."""
    acc: dict[tuple[str, int], list[float]] = defaultdict(list)
    for r in rows:
        if r["method"] == method and r["subset"] == subset and (not scenarios or r["scenario"] in scenarios):
            v = r.get(key, "")
            if v != "" and not (isinstance(v, float) and np.isnan(v)):
                acc[(r["scenario"], int(r["seed"]))].append(float(v))
    return {k: float(np.mean(v)) for k, v in acc.items()}


def build_units(rows: list[dict[str, Any]], methods: list[str], subset: str,
                scenarios: list[str] | None) -> tuple[Units | None, list[tuple[str, int]]]:
    per = {m: {
        "err": _score(rows, m, subset, "mean_l2", scenarios),
        "gap": _score(rows, m, subset, "coverage_gap_pp", scenarios),
        "miss": _score(rows, m, subset, "miss_rate", scenarios),
    } for m in methods}
    common = set.intersection(*[set(per[m]["err"]) & set(per[m]["gap"]) & set(per[m]["miss"])
                                for m in methods]) if methods else set()
    keys = sorted(common)
    if not keys:
        return None, []
    return Units(
        err={m: np.array([per[m]["err"][k] for k in keys]) for m in methods},
        gap={m: np.array([per[m]["gap"][k] for k in keys]) for m in methods},
        miss_pp={m: 100 * np.array([per[m]["miss"][k] for k in keys]) for m in methods},
    ), keys


def mean_table(rows: list[dict[str, Any]], methods: list[str], subset: str) -> list[dict[str, Any]]:
    scen = sorted({r["scenario"] for r in rows})
    out = []
    for sc in scen:
        for m in methods:
            e = _score(rows, m, subset, "mean_l2", [sc])
            g = _score(rows, m, subset, "coverage_gap_pp", [sc])
            c = _score(rows, m, subset, "cov95", [sc])
            ms = _score(rows, m, subset, "miss_rate", [sc])
            if not e:
                continue
            ne = _score(rows, m, subset, "n_eligible_frames", [sc])
            out.append({"scenario": sc, "method": m, "subset": subset, "n_scenes": len(e),
                        "mean_l2_px": float(np.mean(list(e.values()))),
                        "std_across_scenes_px": float(np.std(list(e.values()), ddof=1)) if len(e) > 1 else float("nan"),
                        "cov95": float(np.mean(list(c.values()))),
                        "coverage_gap_pp": float(np.mean(list(g.values()))),
                        "miss_rate": float(np.mean(list(ms.values()))),
                        "n_eligible_frames_total": float(sum(ne.values()))})
    return out


def seed_dispersion(rows: list[dict[str, Any]], scenario: str) -> dict[str, float]:
    """Dispersion de mean_l2 entre les 5 graines d'initialisation (appris, scénario donné)."""
    by_seed: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        if r["method"] == "learned" and r["scenario"] == scenario and r["subset"] == "all":
            by_seed[r["model_seed"]].append(float(r["mean_l2"]))
    means = [float(np.mean(v)) for v in by_seed.values()]
    return {"n_model_seeds": len(means), "mean": float(np.mean(means)),
            "std": float(np.std(means, ddof=1)) if len(means) > 1 else float("nan")}


def h3_online(rows: list[dict[str, Any]]) -> dict[str, Any]:
    res: dict[str, Any] = {"label": "diagnostique ; HOTA non implémenté (IDF1, ID switches seulement)"}
    def per(m: str, k: str) -> dict[tuple[str, int], float]:
        return _score(rows, m, "all", f"online_{k}")
    for b in BASE:
        keys = sorted(set(per("learned", "idf1")) & set(per(b, "idf1")))
        d_idf1 = np.array([per("learned", "idf1")[k] - per(b, "idf1")[k] for k in keys])
        d_sw = np.array([per("learned", "id_switches")[k] - per(b, "id_switches")[k] for k in keys])
        res[b] = {"n_scenes": len(keys), "mean_delta_idf1": float(np.nanmean(d_idf1)),
                  "mean_delta_id_switches": float(np.nanmean(d_sw)),
                  "idf1_not_worse_than_2pts": bool(np.nanmean(d_idf1) >= -0.02),
                  "id_switches_not_worse": bool(np.nanmean(d_sw) <= 0)}
    res["h3_verdict"] = "ok" if all(res[b]["idf1_not_worse_than_2pts"] and res[b]["id_switches_not_worse"]
                                    for b in BASE) else "non_ok"
    return res


def figures(rows: list[dict[str, Any]], analysis: dict[str, Any], fig_dir: Path) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig_dir.mkdir(parents=True, exist_ok=True)
    made = []
    scen = sorted({r["scenario"] for r in rows})
    ms = ["fixed", "confidence", "learned"]
    for key, ylabel, fname in (("mean_l2", "erreur moyenne du centre (px)", "erreur_par_scenario.png"),
                               ("coverage_gap_pp", "écart à la couverture 95 % (points)", "ecart_couverture.png")):
        fig, ax = plt.subplots(figsize=(10, 3.8))
        w = 0.27
        for i, m in enumerate(ms):
            vals, pts = [], []
            for sc in scen:
                d = _score(rows, m, "all", key, [sc])
                vals.append(np.mean(list(d.values())) if d else np.nan)
                pts.append(list(d.values()))
            x = np.arange(len(scen)) + (i - 1) * w
            ax.bar(x, vals, w, color=COLORS[m], label=m)
            for xi, p in zip(x, pts, strict=True):
                ax.plot([xi] * len(p), p, "k.", ms=2.5, alpha=0.6)
        ax.set_xticks(np.arange(len(scen)))
        ax.set_xticklabels(scen, rotation=30, ha="right", fontsize=8)
        ax.set_ylabel(ylabel)
        ax.set_title("Simulation, évaluation sur 5 graines (points = scènes) ; mode verrouillé (oracle)", fontsize=9)
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(fig_dir / fname, dpi=140)
        plt.close(fig)
        made.append(fname)
    # fiabilité (50/80/95 %) sur le scénario principal
    prim = analysis["primary_scenario"]
    fig, ax = plt.subplots(figsize=(4.2, 4.2))
    ax.plot([0, 1], [0, 1], "k--", lw=0.8, label="idéal")
    for m in ms:
        ys = [np.mean(list(_score(rows, m, "all", k, [prim]).values())) for k in ("cov50", "cov80", "cov95")]
        ax.plot([0.5, 0.8, 0.95], ys, "o-", color=COLORS[m], label=m)
    ax.set_xlabel("niveau nominal")
    ax.set_ylabel("couverture observée")
    ax.set_title(f"Fiabilité, scénario {prim}", fontsize=9)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(fig_dir / "fiabilite.png", dpi=140)
    plt.close(fig)
    made.append("fiabilite.png")
    return made


def analyze(run_dir: Path, paper_dir: Path) -> dict[str, Any]:
    rows = load_rows(run_dir)
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    families = sorted({r["method"] for r in rows})
    prim = "hetero"
    analysis: dict[str, Any] = {
        "run_id": manifest["run_id"], "split": manifest["split"], "raw_csv_sha256": sha256_file(run_dir / "raw.csv"),
        "unit": "scène (scénario x graine de simulation)", "primary_scenario": prim,
        "units_note": "erreurs en px ; écarts de couverture en points de pourcentage ; association verrouillée = oracle",
    }
    decisions: dict[str, Any] = {}
    for label, scen_filter, subset in (("H2_primary_hetero_all", [prim], "all"),
                                       ("H2_primary_hetero_degraded", [prim], "degraded"),
                                       ("pooled_all_scenarios_all", None, "all"),
                                       ("pooled_all_scenarios_degraded", None, "degraded")):
        u, keys = build_units(rows, ["fixed", "confidence", "learned"], subset, scen_filter)
        if u is None:
            decisions[label] = {"decision": "insuffisante", "reason": "aucune unité"}
            continue
        d = decide(u, "learned")
        d["units"] = [f"{s}-s{sd}" for s, sd in keys]
        d["exploratory"] = not label.startswith("H2_primary_hetero_all")
        decisions[label] = d
    analysis["decisions"] = decisions
    analysis["means_all"] = mean_table(rows, ["fixed", "confidence", "learned"], "all")
    analysis["means_degraded"] = mean_table(rows, ["fixed", "confidence", "learned"], "degraded")
    analysis["learned_seed_dispersion_hetero"] = seed_dispersion(rows, prim)
    abl = [f for f in families if f.startswith("abl_")]
    analysis["ablations_hetero"] = [x for x in mean_table(rows, ["learned", *abl], "all") if x["scenario"] == prim]
    analysis["h3_online"] = h3_online(rows)
    # sensibilité : mêmes décisions sur le sous-ensemble des scénarios sans bruit hétéroscédastique
    others = sorted({r["scenario"] for r in rows} - {prim})
    u, keys = build_units(rows, ["fixed", "confidence", "learned"], "all", others)
    if u is not None:
        analysis["decisions"]["exploratory_non_hetero_scenarios"] = {**decide(u, "learned"), "exploratory": True}
    analysis["figures"] = figures(rows, analysis, paper_dir / "figures")
    (paper_dir / "tables").mkdir(parents=True, exist_ok=True)
    for name in ("means_all", "means_degraded", "ablations_hetero"):
        tab = analysis[name]
        if tab:
            with open(paper_dir / "tables" / f"{manifest['split']}_{name}.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(tab[0]))
                w.writeheader()
                w.writerows(tab)
    atomic_write_text(run_dir / "analysis.json", json.dumps(analysis, indent=2, sort_keys=True, default=float))
    return analysis
