"""Fournisseurs de R_t (variances diagonales de mesure, en px²).

Les trois comparateurs ne diffèrent QUE par ce module (même Q, P0, détections).
Un fournisseur n'est appelé que pour une détection existante (mesure absente : pas d'appel).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from adas_uncertainty.sim.models import Detection


class RProvider(Protocol):
    name: str

    def __call__(self, det: Detection) -> np.ndarray:
        """Retourne R (2x2, px²) définie positive."""


@dataclass
class FixedR:
    """Comparateur A : R = diag(sigma²) constant."""

    sigma_px: float = 4.0
    name: str = "fixed"

    def __call__(self, det: Detection) -> np.ndarray:
        if not (self.sigma_px > 0 and math.isfinite(self.sigma_px)):
            raise ValueError("sigma_px doit être > 0")
        return np.eye(2) * self.sigma_px**2


@dataclass
class ConfidenceR:
    """Comparateur B : R = sigma0² * (1 + gain*(1-score))², monotone borné en [sigma0², (sigma0 (1+gain))²]."""

    sigma_px: float = 3.0
    gain: float = 2.0
    name: str = "confidence"

    def __call__(self, det: Detection) -> np.ndarray:
        s = det.score
        if not (0.0 <= s <= 1.0) or not math.isfinite(s):
            raise ValueError(f"score hors [0,1] : {s}")
        return np.eye(2) * (self.sigma_px * (1.0 + self.gain * (1.0 - s))) ** 2
