"""Cache immuable de détections par séquence : construit UNE fois, relu par toutes les méthodes.

Le cache contient les détections publiques (boîte, score, indices causaux) au format
``Scene``. Un hash SHA-256 est enregistré ; ``load_cache`` le revérifie (échec explicite
si le fichier a été modifié). Les trois méthodes lisent exactement les mêmes octets.
"""
from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from pathlib import Path

import numpy as np

from adas_uncertainty.common import atomic_write_text, canonical_json, sha256_bytes
from adas_uncertainty.sim.models import FEATURE_NAMES, Detection, Scene

from .adapter import Detector
from .features import compute_features
from .manifest import DetectorManifest


class CacheIntegrityError(RuntimeError):
    pass


def iter_frames(path: Path) -> Iterator[np.ndarray]:
    """Images RGB uint8 d'un dossier (png/jpg triés par nom) ou d'un fichier vidéo."""
    import cv2

    if path.is_dir():
        files = sorted(p for p in path.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg"})
        if not files:
            raise FileNotFoundError(f"aucune image dans {path}")
        for f in files:
            img = cv2.imread(str(f), cv2.IMREAD_COLOR)
            if img is None:
                raise OSError(f"image illisible : {f}")
            yield cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    else:
        cap = cv2.VideoCapture(str(path))
        if not cap.isOpened():
            raise FileNotFoundError(f"vidéo illisible : {path}")
        try:
            while True:
                ok, img = cap.read()
                if not ok:
                    break
                yield cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        finally:
            cap.release()


def build_cache(
    frames: Iterable[np.ndarray],
    detector: Detector,
    sequence_id: str,
    fps: float,
    out_dir: Path,
    *,
    license_note: str,
    pretraining_note: str,
    score_threshold: float,
    weights_sha256: str | None = None,
    weights_source: str | None = None,
    versions: dict[str, str] | None = None,
) -> DetectorManifest:
    dets: list[list[Detection]] = []
    W = H = 0
    for t, img in enumerate(frames):
        H, W = img.shape[:2]
        frame_dets: list[Detection] = []
        for k, d in enumerate(detector.detect(img)):
            feats = compute_features(img, d.bbox_xyxy_px, d.score)
            frame_dets.append(Detection(
                detection_id=f"{sequence_id}-f{t:06d}-d{k:03d}", frame_index=t,
                bbox_xyxy_px=d.bbox_xyxy_px, score=d.score, features=feats,
            ))
        dets.append(frame_dets)
    if not dets:
        raise ValueError("aucune image")
    scene = Scene(
        scene_id=sequence_id, origin="simulated" if sequence_id.startswith("sim") else "kitti",
        width_px=W, height_px=H, timestamps_s=[round(t / fps, 9) for t in range(len(dets))],
        feature_schema=FEATURE_NAMES, detections=dets,
    )
    text = canonical_json(scene.model_dump(mode="json"))
    h = sha256_bytes(text.encode("utf-8"))
    man = DetectorManifest(
        manifest_id=h[:16], detector_id=detector.detector_id, weights_sha256=weights_sha256,
        weights_source=weights_source, license_note=license_note, pretraining_note=pretraining_note,
        score_threshold=score_threshold, sequence_id=sequence_id, n_frames=len(dets),
        width_px=W, height_px=H, fps_assumed=fps, timestamps_source="fps documenté (horodatages absents)",
        detections_sha256=h, n_detections=sum(len(d) for d in dets),
        versions=versions or {}, feature_schema=FEATURE_NAMES,
    )
    atomic_write_text(out_dir / "detections.json", text)
    atomic_write_text(out_dir / "manifest.json", json.dumps(man.model_dump(mode="json"), indent=2, sort_keys=True))
    return man


def load_cache(cache_dir: Path) -> tuple[Scene, DetectorManifest]:
    man = DetectorManifest.model_validate_json((cache_dir / "manifest.json").read_text(encoding="utf-8"))
    raw = (cache_dir / "detections.json").read_bytes()
    if sha256_bytes(raw) != man.detections_sha256:
        raise CacheIntegrityError(f"hash du cache différent du manifeste : {cache_dir}")
    return Scene.model_validate_json(raw), man
