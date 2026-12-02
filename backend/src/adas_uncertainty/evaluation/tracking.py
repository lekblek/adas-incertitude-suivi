"""Métriques de suivi en ligne (secondaires, H3) : IDF1, changements d'identité, fragmentation.

HOTA (TrackEval) n'est PAS implémenté ici : seuls IDF1, ID switches et fragmentation sont
rapportés (écart documenté au journal). Appariement frame par frame : distance centre-centre
<= 0.5 x hauteur de la boîte GT (règle fixée a priori). Les prédictions (sans détection) comptent
comme sorties du suivi (doc 10). Ces métriques utilisent la GT APRÈS l'exécution et ne
concernent que le mode `online` (sans GT à l'exécution).
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np
from scipy.optimize import linear_sum_assignment

from adas_uncertainty.sim.models import SimOutput
from adas_uncertainty.tracking.engine import TrackRecord

MATCH_FACTOR = 0.5


def online_metrics(out: SimOutput, records: list[TrackRecord]) -> dict[str, float]:
    st = out.states_array()
    P, T = st.shape[:2]
    by_frame: dict[int, list[TrackRecord]] = defaultdict(list)
    for r in records:
        by_frame[r.frame].append(r)
    pair_count: dict[tuple[int, int], int] = defaultdict(int)
    last_match: dict[int, int] = {}
    id_switches = frag = 0
    matched_prev = dict.fromkeys(range(P), False)
    ever = dict.fromkeys(range(P), False)
    n_gt = n_tr = tp = 0
    for t in range(T):
        recs = by_frame.get(t, [])
        n_tr += len(recs)
        gt_ids = [p for p in range(P) if out.ground_truth.present[p][t]]
        n_gt += len(gt_ids)
        matched: dict[int, int] = {}
        if recs and gt_ids:
            cost = np.full((len(gt_ids), len(recs)), 1e6)
            for i, p in enumerate(gt_ids):
                h = out.ground_truth.boxes_wh[p][t][1]
                for j, r in enumerate(recs):
                    d = float(np.hypot(r.x[0] - st[p, t, 0], r.x[1] - st[p, t, 1]))
                    if d <= MATCH_FACTOR * h:
                        cost[i, j] = d
            ri, ci = linear_sum_assignment(cost)
            for i, j in zip(ri, ci, strict=True):
                if cost[i, j] < 1e5:
                    matched[gt_ids[i]] = recs[j].track_id
                    pair_count[(gt_ids[i], recs[j].track_id)] += 1
        tp += len(matched)
        for p in gt_ids:
            if p in matched:
                if p in last_match and last_match[p] != matched[p]:
                    id_switches += 1
                if ever[p] and not matched_prev[p]:
                    frag += 1
                last_match[p] = matched[p]
                ever[p] = True
            matched_prev[p] = p in matched
    # IDF1 : affectation globale GT <-> pistes maximisant les frames appariées
    gts = sorted({g for g, _ in pair_count})
    trs = sorted({k for _, k in pair_count})
    idtp = 0
    if gts and trs:
        M = np.zeros((len(gts), len(trs)))
        for (g, k), c in pair_count.items():
            M[gts.index(g), trs.index(k)] = c
        ri, ci = linear_sum_assignment(-M)
        idtp = int(M[ri, ci].sum())
    denom = 2 * idtp + (n_tr - idtp) + (n_gt - idtp)
    return {
        "idf1": 2 * idtp / denom if denom else float("nan"),
        "id_switches": float(id_switches), "fragmentations": float(frag),
        "n_gt_frames": float(n_gt), "n_track_frames": float(n_tr), "n_tp_frames": float(tp),
    }
