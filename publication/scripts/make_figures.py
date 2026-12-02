"""Régénère toutes les figures de la publication (SVG vectoriel + PNG 300 dpi) depuis les exports.

Usage : python publication/scripts/make_figures.py   (depuis la racine du dépôt)
Chaque figure existe en deux langues (suffixes _fr, _en). Aucune donnée n'est saisie à la main.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import NullFormatter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pubdata import LABELS, METHODS, ROOT, boot_ci, load, per_unit

plt.rcParams.update({"svg.fonttype": "none", "font.family": "DejaVu Sans", "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 9,
                     "axes.labelsize": 9, "legend.fontsize": 8, "figure.dpi": 100})
COL = {"fixed": "#4c78a8", "confidence": "#f58518", "learned": "#2f8f4e"}
MK = {"fixed": "o", "confidence": "s", "learned": "^"}
SVG, PNG = ROOT / "publication/figures/svg", ROOT / "publication/figures/png"

TXT = {
    "fr": {"err": "Erreur de centre (px)", "gap": "Écart de couverture 95 % (pp)", "unit_scene": "Scène (graine)",
           "unit_seq": "Séquence KITTI", "mean": "Moyenne ± IC95 % bootstrap (n = 5)",
           "sim": "Simulation (hétéroscédastique, toutes images)", "kitti": "KITTI (test, sous-ensemble dégradé)",
           "q": "Q (px²/s⁴)", "kv": "KITTI validation", "sv": "Simulation hétéroscédastique, validation",
           "res_u": "Résidu u : détection − GT (px)", "res_v": "Résidu v : détection − GT (px)", "n": "effectif",
           "mean_bias": "moyenne", "margin": "marge ±5 %", "ci90": "IC 90 % (moyenne)", "diffx": "Δ erreur (px), appris vs", "arch_title": "Architecture : un seul facteur varie, la covariance de mesure R"},
    "en": {"err": "Centre error (px)", "gap": "95 % coverage gap (pp)", "unit_scene": "Scene (seed)",
           "unit_seq": "KITTI sequence", "mean": "Mean ± 95 % bootstrap CI (n = 5)",
           "sim": "Simulation (heteroscedastic, all frames)", "kitti": "KITTI (test, degraded subset)",
           "q": "Q (px²/s⁴)", "kv": "KITTI validation", "sv": "Simulated heteroscedastic, validation",
           "res_u": "Residual u: detection − GT (px)", "res_v": "Residual v: detection − GT (px)", "n": "count",
           "mean_bias": "mean", "margin": "margin ±5 %", "ci90": "90 % CI (mean)", "diffx": "Δ error (px), learned vs", "arch_title": "Architecture: a single factor varies, the measurement covariance R"},
}


def save(fig, name: str, lang: str) -> None:
    SVG.mkdir(parents=True, exist_ok=True)
    PNG.mkdir(parents=True, exist_ok=True)
    fig.savefig(SVG / f"{name}_{lang}.svg", bbox_inches="tight")
    fig.savefig(PNG / f"{name}_{lang}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def paired(ax, vals: dict[str, dict[str, float]], units: list[str], ylabel: str, lang: str, xlabel: str) -> None:
    x = np.arange(3)
    for u in units:
        ax.plot(x, [vals[m][u] for m in METHODS], color="#9a9a9a", lw=0.8, alpha=0.8, zorder=1)
    for i, m in enumerate(METHODS):
        y = np.array([vals[m][u] for u in units])
        ax.scatter(np.full(y.size, i), y, color=COL[m], marker=MK[m], s=22, zorder=3, edgecolor="white", lw=0.4)
        lo, hi = boot_ci(y)
        ax.errorbar(i + 0.18, y.mean(), yerr=[[y.mean() - lo], [hi - y.mean()]], color=COL[m], capsize=3, lw=1.4,
                    marker="D", ms=4, zorder=4)
    ax.set_xticks(x, [LABELS[lang][m] for m in METHODS])
    ax.set_ylabel(ylabel)
    ax.set_xlabel(xlabel)
    ax.margins(x=0.12)


def fig_results(d: dict, lang: str) -> None:
    t = TXT[lang]
    for tag, rows, scen, sub, ttl, unit_lbl in (
            ("sim", d["sim_raw"], "hetero", "all", t["sim"], t["unit_scene"]),
            ("kitti", d["kitti_raw"], None, "degraded", t["kitti"], t["unit_seq"])):
        e = per_unit(rows, scen, sub, "mean_l2")
        g = per_unit(rows, scen, sub, "coverage_gap_pp")
        units = sorted(set.intersection(*[set(e[m]) for m in METHODS]))
        fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.1))
        paired(axs[0], e, units, t["err"], lang, unit_lbl)
        paired(axs[1], g, units, t["gap"], lang, unit_lbl)
        fig.suptitle(f"{ttl} — {t['mean']}", fontsize=9, y=1.02)
        fig.tight_layout()
        save(fig, f"fig_results_{tag}", lang)


def fig_sensitivity(d: dict, lang: str) -> None:
    t = TXT[lang]
    fig, axs = plt.subplots(2, 3, figsize=(7.6, 4.8), sharex=True)
    for r_i, (dom, ttl) in enumerate((("kitti_validation", t["kv"]), ("sim_hetero_validation", t["sv"]))):
        for c_i, (key, lbl) in enumerate((("err", t["err"]), ("gap", t["gap"]), ("nll", "NLL"))):
            ax = axs[r_i, c_i]
            for m in METHODS:
                rows = sorted([x for x in d["sens"] if x["domain"] == dom and x["method"] == m], key=lambda x: float(x["q"]))
                ax.plot([float(x["q"]) for x in rows], [float(x[key]) for x in rows], color=COL[m], marker=MK[m],
                        ms=4, lw=1.2, label=LABELS[lang][m])
            ax.set_xscale("log")
            if key == "nll":
                ax.set_yscale("log")
                ax.yaxis.set_minor_formatter(NullFormatter())
            if c_i == 0:
                ax.set_title(ttl, loc="left", fontsize=8.5)
            ax.set_ylabel(lbl)
            if r_i == 1:
                ax.set_xlabel(t["q"])
    axs[0, 0].legend(frameon=False)
    fig.tight_layout(w_pad=1.8, h_pad=1.2)
    save(fig, "fig_sensitivity_q", lang)


def fig_residuals(lang: str) -> None:
    from adas_uncertainty.learning.dataset import from_real
    from adas_uncertainty.learning.train import TrainConfig
    from adas_uncertainty.pipeline_kitti import load_outputs

    t = TXT[lang]
    E = np.concatenate([from_real(o, TrainConfig().features).E for o in load_outputs("train")])
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.8))
    for ax, i, lbl in ((axs[0], 0, t["res_u"]), (axs[1], 1, t["res_v"])):
        ax.hist(np.clip(E[:, i], -40, 40), bins=60, color="#7a7a7a", edgecolor="white", lw=0.3)
        ax.axvline(E[:, i].mean(), color="#c0392b", lw=1.4, label=f"{t['mean_bias']} = {E[:, i].mean():.1f}")
        ax.axvline(0, color="black", lw=0.8, ls=":")
        ax.set_xlabel(lbl)
        ax.set_ylabel(t["n"])
        ax.legend(frameon=False)
    fig.tight_layout()
    save(fig, "fig_residuals_kitti_train", lang)


def fig_equivalence(d: dict, lang: str) -> None:
    """E1/E2 : différences appariées par graine (baseline - appris) avec marge d'équivalence ±5 %."""
    t = TXT[lang]
    e = per_unit(d["e1_raw"], "hetero", "all", "mean_l2")
    units = sorted(e["learned"])
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=False)
    for ax, b in zip(axs, ("fixed", "confidence"), strict=True):
        diff = np.array([e[b][u] - e["learned"][u] for u in units])
        margin = 0.05 * np.mean([e[b][u] for u in units])
        ax.axvspan(-margin, margin, color="#d3ecd9", alpha=0.8, label=t["margin"])
        ax.hist(diff, bins=15, color="#7a7a7a", edgecolor="white", lw=0.3)
        m = diff.mean()
        se = diff.std(ddof=1) / np.sqrt(diff.size)
        ax.axvline(0, color="black", lw=0.8, ls=":")
        ax.errorbar(m, ax.get_ylim()[1] * 0.92, xerr=1.6449 * se, color="#c0392b", marker="D", ms=4, capsize=3, lw=1.4,
                    label=t["ci90"])
        ax.set_xlabel(f"{t['diffx']} {LABELS[lang][b]}")
        ax.set_ylabel(t["n"])
        ax.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    save(fig, "fig_equivalence_e1", lang)


def fig_architecture(lang: str) -> None:
    t = TXT[lang]
    fr = lang == "fr"
    fig, ax = plt.subplots(figsize=(7.4, 3.2))
    ax.axis("off")
    ax.set_xlim(0, 108)
    ax.set_ylim(0, 44)

    def box(x, y, w, h, text, fc="#f2f2f2", ec="#555555", bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fc, ec=ec, lw=1))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=7.5, fontweight="bold" if bold else None)

    def arr(x1, y1, x2, y2):
        ax.annotate("", (x2, y2), (x1, y1), arrowprops={"arrowstyle": "->", "lw": 1.1, "color": "#333333"})

    L = {
        "in": ("Image /\nscène simulée", "Image /\nsimulated scene"),
        "det": ("Détecteur figé\n(boîtes, score)", "Frozen detector\n(boxes, score)"),
        "fx": ("R fixe\nσ² I", "Fixed R\nσ² I"),
        "cf": ("R confiance\n(σ(1+g(1−s)))² I", "Confidence R\n(σ(1+g(1−s)))² I"),
        "ln": ("R appris (MLP 2×32)\ndiag(r_u, r_v)", "Learned R (MLP 2×32)\ndiag(r_u, r_v)"),
        "kf": ("Kalman vitesse const.\nmêmes Q, P₀, F, H", "Const.-velocity Kalman\nsame Q, P₀, F, H"),
        "ev": ("Évaluation : erreur,\ncouverture, NLL", "Evaluation: error,\ncoverage, NLL"),
    }
    i = 0 if fr else 1
    box(1, 16, 16, 12, L["in"][i])
    box(23, 16, 18, 12, L["det"][i])
    box(48, 30, 25, 11, L["fx"][i], fc="#dbe6f2")
    box(48, 16, 25, 11, L["cf"][i], fc="#fde5cc")
    box(48, 2, 25, 11, L["ln"][i], fc="#d3ecd9")
    box(80, 16, 26, 12, L["kf"][i], bold=True)
    box(80, 2, 26, 9, L["ev"][i])
    arr(17.4, 22, 22.6, 22)
    for y in (35.5, 21.5, 7.5):
        arr(41.4, 22, 47.6, y)
        arr(73.4, y, 79.6, 22)
    arr(93, 15.6, 93, 11.4)

    ax.text(54, 43.5, t["arch_title"], ha="center", fontsize=9)
    save(fig, "fig_architecture", lang)


def main() -> None:
    d = load()
    for lang in ("fr", "en"):
        fig_results(d, lang)
        fig_sensitivity(d, lang)
        fig_residuals(lang)
        fig_architecture(lang)
        fig_equivalence(d, lang)
    print("figures:", len(list(SVG.glob("*.svg"))), "svg,", len(list(PNG.glob("*.png"))), "png")


if __name__ == "__main__":
    main()
