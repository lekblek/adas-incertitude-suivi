"""MLP de variances de mesure diagonales (doc 05).

    a = MLP(x) in R^2 ;  r_j = r_min,j + (r_max,j - r_min,j) * sigmoid(a_j)   [px²]
r_min > 0 et r_max > r_min garantissent R = diag(r) symétrique définie positive, sans
clipping ni réparation. Les bornes viennent des résidus d'ENTRAÎNEMENT puis sont figées.
"""
from __future__ import annotations

import numpy as np
import torch
from torch import nn


def residual_bounds(E: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Bornes (r_min, r_max) par axe en px², depuis les résidus d'entraînement seulement."""
    e2 = E**2
    med = np.median(e2, axis=0)
    q99 = np.quantile(e2, 0.99, axis=0)
    rmin = np.maximum(0.25, 0.1 * med)
    rmax = np.maximum(2 * q99, 10 * rmin)
    return rmin, rmax


class CovarianceNet(nn.Module):
    def __init__(self, d_in: int, rmin: np.ndarray, rmax: np.ndarray, hidden: int = 32) -> None:
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d_in, hidden), nn.Tanh(), nn.Linear(hidden, hidden),
                                 nn.Tanh(), nn.Linear(hidden, 2))
        self.register_buffer("rmin", torch.tensor(rmin, dtype=torch.float32))
        self.register_buffer("rmax", torch.tensor(rmax, dtype=torch.float32))
        if not (np.all(rmin > 0) and np.all(rmax > rmin)):
            raise ValueError("bornes invalides : 0 < r_min < r_max requis")

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        a = self.net(x)
        return self.rmin + (self.rmax - self.rmin) * torch.sigmoid(a)  # (N, 2) en px²


def gaussian_nll(r: torch.Tensor, e: torch.Tensor) -> torch.Tensor:
    """0.5*(log det R + eᵀR⁻¹e) par échantillon, R diagonale ; moyenne sur les échantillons."""
    return 0.5 * (torch.log(r).sum(1) + (e**2 / r).sum(1))
