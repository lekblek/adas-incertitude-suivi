"""Test d'équivalence TOST sur différences appariées (extension E2, protocole figé avant exécution).

d = métrique(baseline) - métrique(appris) par unité (scène/séquence). Équivalence si l'IC à 90 % de
la moyenne de d est inclus dans ]-marge ; +marge[ (deux tests t unilatéraux, alpha = 0,05).
Un résultat « non concluant » est un résultat valide (faible effectif).
"""
from __future__ import annotations

import numpy as np
from scipy import stats

ALPHA = 0.05
REL_MARGIN_ERR = 0.05  # 5 % de l'erreur moyenne de la baseline comparée
MARGIN_GAP_PP = 2.0


def tost(d: np.ndarray, margin: float, alpha: float = ALPHA) -> dict:
    d = np.asarray(d, dtype=float)
    n = int(d.size)
    if n < 2 or margin <= 0 or not np.all(np.isfinite(d)):
        return {"n": n, "margin": float(margin), "verdict": "non_calculable"}
    m, s = float(d.mean()), float(d.std(ddof=1))
    se = s / np.sqrt(n)
    if se == 0:
        lo = hi = m
        p = 0.0 if abs(m) < margin else 1.0
    else:
        t_crit = stats.t.ppf(1 - alpha, n - 1)
        lo, hi = m - t_crit * se, m + t_crit * se
        p_low = 1 - stats.t.cdf((m + margin) / se, n - 1)   # H0 : mu <= -marge
        p_up = stats.t.cdf((m - margin) / se, n - 1)        # H0 : mu >= +marge
        p = float(max(p_low, p_up))
    inside = (lo > -margin) and (hi < margin)
    if inside:
        verdict = "equivalent"
    elif lo > margin or hi < -margin:
        verdict = "different_hors_marge"
    else:
        verdict = "non_concluant"
    return {"n": n, "mean_diff": m, "sd": s, "ci90": [float(lo), float(hi)], "margin": float(margin),
            "p_tost": p, "verdict": verdict}


def equivalence_vs_baselines(err: dict[str, np.ndarray], gap: dict[str, np.ndarray], learned: str = "learned",
                             baselines: tuple[str, ...] = ("fixed", "confidence")) -> dict:
    out: dict = {}
    for b in baselines:
        out[b] = {
            "error": tost(err[b] - err[learned], REL_MARGIN_ERR * float(err[b].mean())),
            "coverage_gap": tost(gap[b] - gap[learned], MARGIN_GAP_PP),
        }
    return out
