"""Évaluation du filtrage à associations verrouillées (doc 10, comparaison primaire).

Lit les prédictions ET la GT seulement APRÈS l'exécution du suivi.
Dénominateurs explicites : n_eligible (frames GT éligibles), n_pred (avec prédiction),
n_miss (sans prédiction). Score primaire conditionnel aux frames prédites ; miss_rate
rapporté séparément ; pénalité (diagonale image) en sensibilité secondaire.
Agrégation : frames -> trajectoire -> séquence (moyennes non pondérées).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from adas_uncertainty.sim.models import SimOutput
from adas_uncertainty.tracking.engine import TrackRecord
from adas_uncertainty.tracking.kalman import CHI2_2_95

MIN_HEIGHT_PX = 25.0
MIN_CONSECUTIVE = 5


@dataclass
class FrameRow:
    track: int
    frame: int
    degraded: bool
    predicted: bool
    err_px: float
    vel_err_px_s: float
    covered: bool
    nll: float
    coverage50: bool
    coverage80: bool


def _longest_run(flags: list[bool]) -> int:
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return best


def frame_rows(out: SimOutput, records: list[TrackRecord], score_thr: float) -> list[FrameRow]:
    gt = out.ground_truth
    states = out.states_array()
    by_key = {(r.track_id, r.frame): r for r in records}
    det_score: dict[tuple[int, int], float] = {}
    for t, dets in enumerate(out.scene.detections):
        for d in dets:
            p = gt.oracle_assoc[t][d.detection_id]
            if p >= 0:
                det_score[(p, t)] = d.score
    rows: list[FrameRow] = []
    P_n, T = states.shape[:2]
    for p in range(P_n):
        elig = [gt.present[p][t] and gt.boxes_wh[p][t][1] >= MIN_HEIGHT_PX for t in range(T)]
        has_det = any((p, t) in det_score for t in range(T))
        if _longest_run(elig) < MIN_CONSECUTIVE or not has_det:
            continue
        for t in range(T):
            if not elig[t]:
                continue
            sc = det_score.get((p, t))
            degraded = gt.occluded[p][t] or (sc is not None and sc < score_thr)
            r = by_key.get((p, t))
            if r is None:
                rows.append(FrameRow(p, t, degraded, False, math.nan, math.nan, False, math.nan, False, False))
                continue
            e = np.array(r.x[:2]) - states[p, t, :2]
            Pp = np.array(r.P)[:2, :2]
            d2 = float(e @ np.linalg.solve(Pp, e))  # lève si P singulière : échec explicite
            if not np.isfinite(d2):
                raise ValueError("d2 non fini : covariance invalide")
            logdet = float(np.linalg.slogdet(Pp)[1])
            nll = 0.5 * (logdet + d2 + 2 * math.log(2 * math.pi))
            # niveaux de fiabilité 50/80/95 % pour chi2 à 2 ddl : -2 ln(1-p)
            rows.append(FrameRow(
                p, t, degraded, True, float(np.linalg.norm(e)),
                float(np.linalg.norm(np.array(r.x[2:]) - states[p, t, 2:])),
                d2 <= CHI2_2_95, nll,
                d2 <= -2 * math.log(1 - 0.5), d2 <= -2 * math.log(1 - 0.8),
            ))
    return rows


def _agg(rows: list[FrameRow], diag_px: float) -> dict[str, float]:
    tracks = sorted({r.track for r in rows})
    per: list[dict[str, float]] = []
    for p in tracks:
        rr = [r for r in rows if r.track == p]
        pr = [r for r in rr if r.predicted]
        if not rr:
            continue
        item = {"n_elig": float(len(rr)), "n_pred": float(len(pr)), "n_miss": float(len(rr) - len(pr))}
        if pr:
            e = np.array([r.err_px for r in pr])
            item.update(
                mean_l2=float(e.mean()), rmse=float(np.sqrt((e**2).mean())),
                cov95=float(np.mean([r.covered for r in pr])),
                cov50=float(np.mean([r.coverage50 for r in pr])),
                cov80=float(np.mean([r.coverage80 for r in pr])),
                nll=float(np.mean([r.nll for r in pr])),
                vel_rmse=float(np.sqrt(np.mean([r.vel_err_px_s**2 for r in pr]))),
            )
        item["mean_l2_penalized"] = float(
            np.mean([r.err_px if r.predicted else diag_px for r in rr])
        )
        per.append(item)
    n_elig = sum(i["n_elig"] for i in per)
    n_pred = sum(i["n_pred"] for i in per)
    res: dict[str, float] = {
        "n_tracks": float(len(per)), "n_eligible_frames": n_elig, "n_pred_frames": n_pred,
        "n_miss_frames": n_elig - n_pred, "miss_rate": (n_elig - n_pred) / n_elig if n_elig else math.nan,
    }
    for k in ("mean_l2", "rmse", "cov95", "cov50", "cov80", "nll", "vel_rmse", "mean_l2_penalized"):
        vals = [i[k] for i in per if k in i]
        res[k] = float(np.mean(vals)) if vals else math.nan
    res["coverage_gap_pp"] = 100 * abs(res["cov95"] - 0.95) if not math.isnan(res["cov95"]) else math.nan
    return res


def evaluate_locked(
    out: SimOutput, records: list[TrackRecord], score_thr: float = 0.0
) -> dict[str, dict[str, float]]:
    """Métriques de la séquence pour les sous-ensembles all / degraded / normal."""
    diag = math.hypot(out.scene.width_px, out.scene.height_px)
    rows = frame_rows(out, records, score_thr)
    return {
        "all": _agg(rows, diag),
        "degraded": _agg([r for r in rows if r.degraded], diag),
        "normal": _agg([r for r in rows if not r.degraded], diag),
    }
