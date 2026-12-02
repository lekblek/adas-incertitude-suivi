"""Filtre de Kalman à vitesse constante pour le centre d'une boîte (pixels).

État x = [u, v, du, dv] (px, px/s). Observation z = [u, v] (px).

Points numériques difficiles, expliqués :
  * Le gain K = P- Hᵀ S⁻¹ est obtenu en RÉSOLVANT S Kᵀ = H P- (factorisation de Cholesky
    de S), jamais en inversant S : plus stable et plus rapide.
  * La covariance a posteriori utilise la forme de Joseph
        P+ = (I - K H) P- (I - K H)ᵀ + K R Kᵀ
    qui reste symétrique semi-définie positive même si K est imprécis ou R très petit,
    contrairement à P+ = (I - K H) P- qui peut perdre cette propriété par arrondi.
  * Aucune réparation silencieuse : un état non fini, un dt <= 0 ou une covariance non
    SPD lève ``TrackingError`` (traçable, voir doc 04).
  * Observation absente : ``predict`` seul. On n'invente pas de mesure.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.linalg import cho_factor, cho_solve

H = np.array([[1.0, 0, 0, 0], [0, 1.0, 0, 0]])
CHI2_2_95 = 5.991464547107979  # quantile 95 % de chi2 à 2 ddl


class TrackingError(RuntimeError):
    """Cas dégénéré explicite (non-finitude, dt invalide, covariance non SPD)."""


def transition(dt: float) -> np.ndarray:
    F = np.eye(4)
    F[0, 2] = F[1, 3] = dt
    return F


def process_noise(dt: float, q: float) -> np.ndarray:
    """Accélération blanche par axe, q en px²/s⁴, ordre [u, v, du, dv]."""
    Q = np.zeros((4, 4))
    for pos, vel in ((0, 2), (1, 3)):
        Q[pos, pos] = q * dt**4 / 4
        Q[pos, vel] = Q[vel, pos] = q * dt**3 / 2
        Q[vel, vel] = q * dt**2
    return Q


def check_spd(P: np.ndarray, name: str, tol: float = 1e-9) -> None:
    if not np.all(np.isfinite(P)):
        raise TrackingError(f"{name} contient des valeurs non finies")
    scale = max(1.0, float(np.max(np.abs(P))))
    if np.max(np.abs(P - P.T)) > 1e-6 * scale:
        raise TrackingError(f"{name} non symétrique")
    if np.linalg.eigvalsh((P + P.T) / 2).min() < -tol * scale:
        raise TrackingError(f"{name} non semi-définie positive")


@dataclass
class KalmanParams:
    q: float = 30.0  # px²/s⁴
    p0_std: tuple[float, float, float, float] = (10.0, 10.0, 30.0, 30.0)  # px, px, px/s, px/s
    dt_min: float = 1e-4
    dt_max: float = 5.0


class KalmanCV:
    def __init__(self, z0: np.ndarray, params: KalmanParams) -> None:
        self.params = params
        self.x = np.array([z0[0], z0[1], 0.0, 0.0], dtype=float)
        self.P = np.diag(np.asarray(params.p0_std, dtype=float) ** 2)
        check_spd(self.P, "P0")

    def predict(self, dt: float) -> None:
        if not np.isfinite(dt) or not (self.params.dt_min <= dt <= self.params.dt_max):
            raise TrackingError(f"dt invalide : {dt}")
        F = transition(dt)
        self.x = F @ self.x
        self.P = F @ self.P @ F.T + process_noise(dt, self.params.q)
        self.P = (self.P + self.P.T) / 2
        self._check()

    def innovation_cov(self, R: np.ndarray) -> np.ndarray:
        return H @ self.P @ H.T + R

    def update(self, z: np.ndarray, R: np.ndarray) -> None:
        check_spd(R, "R")
        if np.linalg.eigvalsh(R).min() <= 0:
            raise TrackingError("R doit être définie positive")
        if not np.all(np.isfinite(z)):
            raise TrackingError("observation non finie")
        y = z - H @ self.x
        S = self.innovation_cov(R)
        try:
            cf = cho_factor(S, lower=True)
            K = cho_solve(cf, H @ self.P).T  # = P Hᵀ S⁻¹ car S et P symétriques
        except np.linalg.LinAlgError as e:
            raise TrackingError(f"S non factorisable (Cholesky) : {e}") from e
        self.x = self.x + K @ y
        IKH = np.eye(4) - K @ H
        self.P = IKH @ self.P @ IKH.T + K @ R @ K.T  # Joseph
        self.P = (self.P + self.P.T) / 2
        self._check()

    def position_cov(self) -> np.ndarray:
        return self.P[:2, :2].copy()

    def _check(self) -> None:
        if not np.all(np.isfinite(self.x)):
            raise TrackingError("état non fini")
        check_spd(self.P, "P")
