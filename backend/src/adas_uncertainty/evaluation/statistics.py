"""Statistiques de décision H1/H2 (doc 03/10) : bootstrap de séquences appariées.

Unité d'analyse = séquence (réel) ou scène (simulation). Jamais de bootstrap sur les frames.
Règle (clarification C1, journal) : effet >= seuil face au MEILLEUR comparateur de chaque
métrique, et IC95 % appariés excluant zéro dans le sens favorable face aux DEUX comparateurs.
Décisions : soutenue | non_soutenue | insuffisante.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

B = 10_000
BOOT_SEED = 20261202
GAIN_MIN = 0.05
GAP_MIN_PP = 2.0
MISS_MAX_PP = 2.0
MIN_UNITS = 5


def paired_bootstrap_ci(d: np.ndarray, b: int = B, seed: int = BOOT_SEED) -> tuple[float, float]:
    """IC percentile [2,5 %, 97,5 %] de la moyenne des différences appariées (par unité)."""
    d = np.asarray(d, dtype=float)
    if d.size < 2 or not np.all(np.isfinite(d)):
        raise ValueError("IC non calculable (moins de 2 unités ou valeurs non finies)")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, d.size, size=(b, d.size))
    means = d[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi)


def leave_one_out(err_gain: np.ndarray) -> list[float]:
    return [float(np.delete(err_gain, i).mean()) for i in range(err_gain.size)]


@dataclass
class Units:
    """Scores par unité (séquence/scène), alignés. err en px, gap en points de %, miss en points."""

    err: dict[str, np.ndarray]
    gap: dict[str, np.ndarray]
    miss_pp: dict[str, np.ndarray]


def decide(u: Units, learned: str, baselines: tuple[str, str] = ("fixed", "confidence"),
           min_units: int = MIN_UNITS) -> dict:
    n = int(u.err[learned].size)
    out: dict = {"n_units": n, "learned": learned, "baselines": list(baselines)}
    if n < min_units:
        out.update(decision="insuffisante", reason=f"moins de {min_units} unités")
        return out
    try:
        det: dict = {}
        for b in baselines:
            d_err = u.err[b] - u.err[learned]          # >0 : le modèle appris est meilleur
            d_gap = u.gap[b] - u.gap[learned]          # >0 : meilleure calibration
            det[b] = {
                "err_diff_px": float(d_err.mean()), "err_ci": paired_bootstrap_ci(d_err),
                "gap_diff_pp": float(d_gap.mean()), "gap_ci": paired_bootstrap_ci(d_gap),
            }
    except ValueError as e:
        out.update(decision="insuffisante", reason=str(e))
        return out
    mean_err = {b: float(u.err[b].mean()) for b in baselines}
    mean_gap = {b: float(u.gap[b].mean()) for b in baselines}
    best_err = min(mean_err.values())
    best_gap = min(mean_gap.values())
    gain = (best_err - float(u.err[learned].mean())) / best_err if best_err > 0 else float("nan")
    gap_improvement = best_gap - float(u.gap[learned].mean())
    miss_excess = {b: float(u.miss_pp[learned].mean() - u.miss_pp[b].mean()) for b in baselines}
    ci_ok = all(det[b]["err_ci"][0] > 0 and det[b]["gap_ci"][0] > 0 for b in baselines)
    effect_ok = gain >= GAIN_MIN and gap_improvement >= GAP_MIN_PP
    miss_ok = all(v <= MISS_MAX_PP for v in miss_excess.values())
    out.update(
        details=det, gain_vs_best=gain, gap_improvement_pp_vs_best=gap_improvement,
        miss_excess_pp=miss_excess, ci_ok=ci_ok, effect_ok=effect_ok, miss_ok=miss_ok,
        loo_err_diff_px={b: leave_one_out(u.err[b] - u.err[learned]) for b in baselines},
        individual={"err_diff_px": {b: (u.err[b] - u.err[learned]).tolist() for b in baselines},
                    "gap_diff_pp": {b: (u.gap[b] - u.gap[learned]).tolist() for b in baselines}},
        decision="soutenue" if (ci_ok and effect_ok and miss_ok) else "non_soutenue",
    )
    return out
