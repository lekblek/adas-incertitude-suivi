"""Manifeste d'un cache de détections (traçabilité, doc 09/11)."""
from __future__ import annotations

from pydantic import BaseModel


class DetectorManifest(BaseModel):
    manifest_id: str
    detector_id: str
    weights_sha256: str | None
    weights_source: str | None
    license_note: str
    pretraining_note: str
    score_threshold: float
    class_filter: str = "person"
    sequence_id: str
    n_frames: int
    width_px: int
    height_px: int
    fps_assumed: float
    timestamps_source: str  # « fps documenté » ou « fichier »
    detections_sha256: str
    n_detections: int
    versions: dict[str, str]
    feature_schema: tuple[str, ...]
