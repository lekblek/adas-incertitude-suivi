"""Construction d'un cache de détections depuis un YAML (commande ``detect``)."""
from __future__ import annotations

from pathlib import Path

import yaml

from .adapter import TorchvisionFasterRCNN
from .cache import build_cache, iter_frames
from .manifest import DetectorManifest

LICENSE_NOTE = (
    "Poids torchvision Faster R-CNN ResNet-50 FPN COCO_V1 : code torchvision sous licence BSD-3 ; "
    "poids entraînés sur COCO train2017 (annotations CC BY 4.0, images Flickr sous licences variées). "
    "Vérifier les conditions avant toute redistribution des poids."
)
PRETRAIN_NOTE = (
    "Pré-entraîné sur COCO train2017 uniquement (aucune image KITTI dans l'entraînement documenté), "
    "mais KITTI et COCO partagent des scènes urbaines : proximité de domaine possible, non quantifiée."
)


def detect_from_config(path: Path) -> DetectorManifest:
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    det = TorchvisionFasterRCNN(cfg["score_threshold"], cfg.get("device", "cpu"))
    return build_cache(
        iter_frames(Path(cfg["input"])), det, cfg["sequence_id"], float(cfg["fps"]),
        Path(cfg["out_dir"]), license_note=LICENSE_NOTE, pretraining_note=PRETRAIN_NOTE,
        score_threshold=cfg["score_threshold"], weights_sha256=det.weights_sha256(),
        weights_source=det.weights_url, versions=det.versions,
    )
