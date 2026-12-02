"""Visualisation simple d'une scène simulée (centres en pixels, repère image)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .models import SimOutput


def plot_scene(out: SimOutput, path: Path) -> None:
    st = out.states_array()
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for p in range(st.shape[0]):
        ax.plot(st[p, :, 0], st[p, :, 1], "-", lw=1.2, label=f"GT piéton {p}")
        occ = [t for t, o in enumerate(out.ground_truth.occluded[p]) if o]
        if occ:
            ax.plot(st[p, occ, 0], st[p, occ, 1], "k|", ms=10, label=f"occlusion piéton {p}")
    for t, dets in enumerate(out.scene.detections):
        for d in dets:
            x1, y1, x2, y2 = d.bbox_xyxy_px
            lab = out.ground_truth.oracle_assoc[t][d.detection_id]
            ax.plot((x1 + x2) / 2, (y1 + y2) / 2, "x" if lab >= 0 else "r+", ms=3, color="gray")
    ax.set_xlim(0, out.scene.width_px)
    ax.set_ylim(out.scene.height_px, 0)  # axe v vers le bas (repère image)
    ax.set_xlabel("u (px)")
    ax.set_ylabel("v (px)")
    ax.set_title(f"{out.scene.scene_id} : GT (lignes) et détections (x ; + rouge = faux positif)")
    ax.legend(fontsize=6)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)
