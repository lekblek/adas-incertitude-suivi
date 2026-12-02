"""Appariement détections <-> boîtes GT piéton (IoU + affectation de Hongrie), image par image.

Sert (i) à construire les résidus d'entraînement (train uniquement), (ii) à l'association
verrouillée « oracle » du diagnostic. Les détections dans une région DontCare ne sont ni
appariées ni comptées comme erreur : elles sont marquées -1 et ignorées par le moteur.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linear_sum_assignment

from adas_uncertainty.data.kitti import FPS, OCCLUDED_MIN_LEVEL, KittiSequence
from adas_uncertainty.sim.models import GroundTruth, Scene
from adas_uncertainty.tracking.engine import iou

IOU_MATCH = 0.5  # seuil a priori ; réglable sur VALIDATION seulement (journal)


@dataclass
class RealOutput:
    """Duck-typing de SimOutput pour evaluate_locked / tune (champs scene, ground_truth)."""

    scene: Scene
    ground_truth: GroundTruth
    track_ids: list[int]  # indice piéton -> track_id KITTI

    def states_array(self) -> np.ndarray:
        return np.asarray(self.ground_truth.states, dtype=float)


def _dontcare_overlap(box: tuple[float, float, float, float], regions: list[tuple[float, ...]]) -> bool:
    area = max(1e-9, (box[2] - box[0]) * (box[3] - box[1]))
    for r in regions:
        ix = max(0.0, min(box[2], r[2]) - max(box[0], r[0]))
        iy = max(0.0, min(box[3], r[3]) - max(box[1], r[1]))
        if ix * iy / area >= 0.5:
            return True
    return False


def build_real_output(scene: Scene, seq: KittiSequence, iou_thr: float = IOU_MATCH) -> RealOutput:
    tids = sorted(seq.pedestrians)
    T = seq.n_frames
    if len(scene.detections) != T:
        raise ValueError(f"{seq.seq_id}: {len(scene.detections)} frames détectées pour {T} images")
    P = len(tids)
    states = np.zeros((P, T, 4))
    present = np.zeros((P, T), dtype=bool)
    occluded = np.zeros((P, T), dtype=bool)
    wh = [[(0.0, 0.0)] * T for _ in range(P)]
    boxes: list[dict[int, tuple[float, float, float, float]]] = [{} for _ in range(T)]
    for p, tid in enumerate(tids):
        for b in seq.pedestrians[tid]:
            f = b.frame
            u, v = (b.box[0] + b.box[2]) / 2, (b.box[1] + b.box[3]) / 2
            states[p, f, :2] = (u, v)
            present[p, f] = True
            occluded[p, f] = b.occluded >= OCCLUDED_MIN_LEVEL
            wh[p][f] = (b.box[2] - b.box[0], b.box[3] - b.box[1])
            boxes[f][p] = b.box
        # vitesse = différence finie du centre GT (PROXY bruité, exploratoire uniquement)
        for f in range(1, T):
            if present[p, f] and present[p, f - 1]:
                states[p, f, 2:] = (states[p, f, :2] - states[p, f - 1, :2]) * FPS
    assoc: list[dict[str, int]] = []
    for f in range(T):
        dets = scene.detections[f]
        m = {d.detection_id: -1 for d in dets}
        ps = list(boxes[f])
        if dets and ps:
            cost = np.full((len(ps), len(dets)), 1e6)
            for i, p in enumerate(ps):
                for j, d in enumerate(dets):
                    ov = iou(boxes[f][p], d.bbox_xyxy_px)
                    if ov >= iou_thr:
                        cost[i, j] = 1 - ov
            ri, ci = linear_sum_assignment(cost)
            for i, j in zip(ri, ci, strict=True):
                if cost[i, j] < 1e5:
                    m[dets[j].detection_id] = ps[i]
        for d in dets:  # DontCare : jamais compté comme faux positif
            if m[d.detection_id] == -1 and _dontcare_overlap(d.bbox_xyxy_px, seq.dontcare.get(f, [])):
                m[d.detection_id] = -1
        assoc.append(m)
    gt = GroundTruth(
        states=states.tolist(), present=present.tolist(), occluded=occluded.tolist(),
        boxes_wh=wh, oracle_assoc=assoc,
    )
    return RealOutput(scene, gt, tids)
