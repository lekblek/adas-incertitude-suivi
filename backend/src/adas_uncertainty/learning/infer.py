"""Fournisseur de R appris pour le moteur de suivi (comparateur C).

Appelé UNIQUEMENT pour une détection existante (mesure absente : le réseau n'est pas appelé).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import torch

from adas_uncertainty.sim.models import Detection

from .features import Normalizer, feature_matrix
from .network import CovarianceNet


@dataclass
class LearnedR:
    net: CovarianceNet
    norm: Normalizer
    features: list[str]
    name: str = "learned"
    calls: int = field(default=0)

    @classmethod
    def load(cls, path: Path) -> LearnedR:
        ck = torch.load(path, map_location="cpu", weights_only=False)
        net = CovarianceNet(len(ck["mean"]), ck["rmin"], ck["rmax"], ck["hidden"])
        net.load_state_dict(ck["state_dict"])
        net.eval()
        return cls(net, Normalizer(ck["mean"], ck["std"]), ck["features"])

    def __call__(self, det: Detection) -> np.ndarray:
        X = feature_matrix([det], self.features)  # rejette NaN / hors plage
        with torch.no_grad():
            r = self.net(torch.tensor(self.norm(X), dtype=torch.float32))[0].numpy().astype(float)
        self.calls += 1
        return np.diag(r)
