"""Construction des paires (indices, résidu de détection) pour l'entraînement.

Cible : e = z_det - z_GT (px). On entraîne la covariance de l'ERREUR DE DÉTECTION,
pas la covariance a posteriori de la trajectoire (doc 05).
Les faux positifs (pas de GT) sont exclus et comptés dans le journal d'exclusions.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from adas_uncertainty.sim.models import SimOutput

from .features import feature_matrix


@dataclass
class SeqData:
    seq_id: str
    X: np.ndarray  # (N, d) indices bruts
    E: np.ndarray  # (N, 2) résidus en px
    excluded: dict[str, int] = field(default_factory=dict)


def from_simulation(out: SimOutput, names: Sequence[str]) -> SeqData:
    states = out.states_array()
    dets, resid = [], []
    n_fp = 0
    for t, frame in enumerate(out.scene.detections):
        for d in frame:
            p = out.ground_truth.oracle_assoc[t][d.detection_id]
            if p < 0:
                n_fp += 1
                continue
            x1, y1, x2, y2 = d.bbox_xyxy_px
            resid.append([(x1 + x2) / 2 - states[p, t, 0], (y1 + y2) / 2 - states[p, t, 1]])
            dets.append(d)
    X = feature_matrix(dets, names)
    return SeqData(out.scene.scene_id, X, np.array(resid).reshape(-1, 2), {"false_positive": n_fp})


def from_real(out: object, names: Sequence[str]) -> SeqData:
    """Résidus (détection - GT) d'une séquence réelle appariée (RealOutput), train/validation seulement."""
    states = out.states_array()  # type: ignore[attr-defined]
    dets, resid = [], []
    n_fp = 0
    for t, frame in enumerate(out.scene.detections):  # type: ignore[attr-defined]
        for d in frame:
            p = out.ground_truth.oracle_assoc[t][d.detection_id]  # type: ignore[attr-defined]
            if p < 0:
                n_fp += 1
                continue
            x1, y1, x2, y2 = d.bbox_xyxy_px
            resid.append([(x1 + x2) / 2 - states[p, t, 0], (y1 + y2) / 2 - states[p, t, 1]])
            dets.append(d)
    X = feature_matrix(dets, names)
    return SeqData(out.scene.scene_id, X, np.array(resid).reshape(-1, 2), {"false_positive": n_fp})  # type: ignore[attr-defined]
