"""Moteur de suivi commun aux trois méthodes (mêmes Q, P0, détections, cycle de vie).

Deux modes d'association :
  * ``locked`` : association ORACLE issue de la vérité terrain (diagnostic de recherche,
    isole l'effet de R sur l'estimation). Ne jamais présenter comme performance opérationnelle.
  * ``online`` : coût 1-IoU entre la boîte prédite et la détection, affectation de Hongrie,
    gating de Mahalanobis (utilise S, donc R : R influence les associations) + IoU minimal.
    Aucune GT.
Cycle de vie identique : un suivi naît d'une détection (score >= init_score en online ; la
première détection d'une identité en locked), meurt après ``max_gap`` prédictions consécutives.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

import numpy as np
from scipy.optimize import linear_sum_assignment

from adas_uncertainty.sim.models import Detection, Scene

from .kalman import KalmanCV, KalmanParams
from .providers import RProvider

CHI2_2_99 = 9.21034037197618


@dataclass
class TrackerParams:
    kalman: KalmanParams = field(default_factory=KalmanParams)
    max_gap: int = 5
    init_score: float = 0.0
    gate_chi2: float = CHI2_2_99
    iou_min: float = 0.05


@dataclass
class TrackRecord:
    track_id: int
    frame: int
    x: list[float]  # [u, v, du, dv]
    P: list[list[float]]
    R: list[list[float]] | None  # None si mode != update
    mode: Literal["init", "predict", "update"]
    detection_id: str | None
    bbox_xyxy_px: tuple[float, float, float, float]  # boîte affichée (dernière taille connue)


def iou(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def center(d: Detection) -> np.ndarray:
    x1, y1, x2, y2 = d.bbox_xyxy_px
    return np.array([(x1 + x2) / 2, (y1 + y2) / 2])


class _Track:
    def __init__(self, tid: int, det: Detection, kp: KalmanParams) -> None:
        self.id = tid
        self.kf = KalmanCV(center(det), kp)
        x1, y1, x2, y2 = det.bbox_xyxy_px
        self.w, self.h = x2 - x1, y2 - y1
        self.gap = 0

    def box(self) -> tuple[float, float, float, float]:
        u, v = self.kf.x[0], self.kf.x[1]
        return (u - self.w / 2, v - self.h / 2, u + self.w / 2, v + self.h / 2)

    def record(self, frame: int, mode: str, R: np.ndarray | None, det_id: str | None) -> TrackRecord:
        return TrackRecord(
            track_id=self.id, frame=frame, x=self.kf.x.tolist(), P=self.kf.P.tolist(),
            R=None if R is None else R.tolist(), mode=mode,  # type: ignore[arg-type]
            detection_id=det_id, bbox_xyxy_px=self.box(),
        )


def run_tracker(
    scene: Scene,
    provider: RProvider,
    params: TrackerParams,
    mode: Literal["locked", "online"],
    oracle_assoc: list[dict[str, int]] | None = None,
) -> list[TrackRecord]:
    """Exécute le suivi. ``oracle_assoc`` est requis (et seulement lu) en mode locked."""
    if mode == "locked" and oracle_assoc is None:
        raise ValueError("mode locked : oracle_assoc requis (diagnostic uniquement)")
    ts = scene.timestamps_s
    tracks: list[_Track] = []
    out: list[TrackRecord] = []
    next_id = 0
    for t, dets in enumerate(scene.detections):
        dt = ts[t] - ts[t - 1] if t > 0 else 0.0
        if t > 0:
            for tr in tracks:
                tr.kf.predict(dt)
        matches: dict[int, tuple[Detection, np.ndarray]] = {}  # index track -> (det, R)
        used: set[str] = set()
        if mode == "locked":
            assert oracle_assoc is not None
            by_ped = {p: d for d in dets if (p := oracle_assoc[t][d.detection_id]) >= 0}
            for i, tr in enumerate(tracks):
                if tr.id in by_ped:
                    matches[i] = (by_ped[tr.id], provider(by_ped[tr.id]))
                    used.add(by_ped[tr.id].detection_id)
        elif tracks and dets:
            Rs = [provider(d) for d in dets]  # R par détection (peut changer le gating)
            cost = np.full((len(tracks), len(dets)), 1e6)
            for i, tr in enumerate(tracks):
                for j, d in enumerate(dets):
                    ov = iou(tr.box(), d.bbox_xyxy_px)
                    if ov < params.iou_min:
                        continue
                    y = center(d) - tr.kf.x[:2]
                    S = tr.kf.innovation_cov(Rs[j])
                    m2 = float(y @ np.linalg.solve(S, y))
                    if m2 <= params.gate_chi2:
                        cost[i, j] = 1.0 - ov
            ri, ci = linear_sum_assignment(cost)
            for i, j in zip(ri, ci, strict=True):
                if cost[i, j] < 1e5:
                    matches[int(i)] = (dets[j], Rs[j])
                    used.add(dets[j].detection_id)
        # mises à jour / prédictions
        alive: list[_Track] = []
        for i, tr in enumerate(tracks):
            if i in matches:
                d, R = matches[i]
                tr.kf.update(center(d), R)
                x1, y1, x2, y2 = d.bbox_xyxy_px
                tr.w, tr.h, tr.gap = x2 - x1, y2 - y1, 0
                out.append(tr.record(t, "update", R, d.detection_id))
                alive.append(tr)
            else:
                tr.gap += 1
                if tr.gap <= params.max_gap:
                    out.append(tr.record(t, "predict", None, None))
                    alive.append(tr)
        tracks = alive
        # naissances
        for d in dets:
            if d.detection_id in used:
                continue
            if mode == "locked":
                assert oracle_assoc is not None
                p = oracle_assoc[t][d.detection_id]
                if p < 0 or any(tr.id == p for tr in tracks):
                    continue
                tid = p
            else:
                if d.score < params.init_score:
                    continue
                tid = next_id
                next_id += 1
            tr = _Track(tid, d, params.kalman)
            tracks.append(tr)
            out.append(tr.record(t, "init", None, d.detection_id))
    return out
