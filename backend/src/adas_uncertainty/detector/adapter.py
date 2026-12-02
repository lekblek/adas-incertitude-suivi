"""Adaptateurs de détecteur figé. Une seule passe sert à bâtir le cache (voir cache.py)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

COCO_PERSON = 1  # indice de la classe « person » dans torchvision (COCO, 91 indices)


@dataclass(frozen=True)
class RawDetection:
    bbox_xyxy_px: tuple[float, float, float, float]
    score: float


class Detector(Protocol):
    detector_id: str

    def detect(self, image_rgb: np.ndarray) -> list[RawDetection]:
        """Détections « piéton » d'une image RGB uint8 HxWx3."""


class StubDetector:
    """Détecteur déterministe pour les tests (aucun poids)."""

    detector_id = "stub-v1"

    def __init__(self, boxes_per_frame: list[list[tuple[float, float, float, float, float]]]) -> None:
        self._boxes = boxes_per_frame
        self._i = 0

    def detect(self, image_rgb: np.ndarray) -> list[RawDetection]:
        b = self._boxes[self._i % len(self._boxes)]
        self._i += 1
        return [RawDetection((x1, y1, x2, y2), s) for x1, y1, x2, y2, s in b]


class TorchvisionFasterRCNN:
    """Faster R-CNN ResNet-50 FPN pré-entraîné sur COCO (torchvision), classe personne.

    Poids : ``FasterRCNN_ResNet50_FPN_Weights.COCO_V1`` (téléchargés par torchvision depuis
    download.pytorch.org). Pré-entraîné sur COCO train2017 : pas d'image KITTI ; un risque
    de proximité de domaine existe et est documenté dans la notice (doc 09).
    Le seuil de score est FIXÉ à la construction du cache et enregistré au manifeste.
    """

    def __init__(self, score_threshold: float, device: str = "cpu") -> None:
        import torch
        import torchvision
        from torchvision.models.detection import (
            FasterRCNN_ResNet50_FPN_Weights,
            fasterrcnn_resnet50_fpn,
        )

        weights = FasterRCNN_ResNet50_FPN_Weights.COCO_V1
        self.model = fasterrcnn_resnet50_fpn(weights=weights, box_score_thresh=score_threshold)
        self.model.eval().to(device)
        self.device = device
        self.score_threshold = score_threshold
        self.detector_id = "torchvision-fasterrcnn_resnet50_fpn-COCO_V1"
        self.weights_url = weights.url
        self.versions = {"torch": torch.__version__, "torchvision": torchvision.__version__}

    def detect(self, image_rgb: np.ndarray) -> list[RawDetection]:
        import torch

        t = torch.from_numpy(image_rgb).permute(2, 0, 1).float().div(255.0).to(self.device)
        with torch.no_grad():
            o = self.model([t])[0]
        res: list[RawDetection] = []
        for box, lab, sc in zip(o["boxes"].cpu().numpy(), o["labels"].cpu().numpy(),
                                o["scores"].cpu().numpy(), strict=True):
            if int(lab) == COCO_PERSON and float(sc) >= self.score_threshold:
                res.append(RawDetection(tuple(float(v) for v in box), float(sc)))  # type: ignore[arg-type]
        return res

    def weights_sha256(self) -> str:
        import torch

        from adas_uncertainty.common import sha256_file

        fname = Path(torch.hub.get_dir()) / "checkpoints" / Path(self.weights_url).name
        return sha256_file(fname)
