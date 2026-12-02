"""Entrées causales du réseau de covariance (doc 05) : seulement les indices du détecteur.

Rejet explicite des NaN ou valeurs hors plage : aucune réparation silencieuse.
La normalisation (moyenne/écart-type) est apprise sur le TRAIN puis figée.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from adas_uncertainty.sim.models import FEATURE_NAMES, Detection

FEATURE_RANGE = (-0.5, 1.5)


class FeatureError(ValueError):
    pass


def feature_matrix(dets: Sequence[Detection], names: Sequence[str] = FEATURE_NAMES) -> np.ndarray:
    """(N, len(names)) ; ``names`` vide -> colonne constante (ablation « R appris constant »)."""
    if not dets:
        return np.zeros((0, max(1, len(names))))
    idx = [FEATURE_NAMES.index(n) for n in names]
    X = np.array([d.features for d in dets], dtype=float)
    if not np.all(np.isfinite(X)):
        raise FeatureError("caractéristiques non finies")
    if X.min() < FEATURE_RANGE[0] or X.max() > FEATURE_RANGE[1]:
        raise FeatureError(f"caractéristiques hors plage {FEATURE_RANGE}")
    if not idx:
        return np.ones((len(dets), 1))
    return X[:, idx]


class Normalizer:
    def __init__(self, mean: np.ndarray, std: np.ndarray) -> None:
        self.mean, self.std = mean, std

    @classmethod
    def fit(cls, X: np.ndarray) -> Normalizer:
        mean, std = X.mean(0), X.std(0)
        std = np.where(std < 1e-6, 1.0, std)
        return cls(mean, std)

    def __call__(self, X: np.ndarray) -> np.ndarray:
        return (X - self.mean) / self.std
