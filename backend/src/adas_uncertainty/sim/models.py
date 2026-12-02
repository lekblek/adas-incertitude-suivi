"""Contrats de données du simulateur.

Séparation stricte (doc 04/05/11) :
  * ``Scene`` : ce que voit un tracker (public, sans GT) ;
  * ``GroundTruth`` : états vrais, occlusions, identités (jamais donnés à un filtre
    en suivi en ligne) ;
  * ``Hidden`` : paramètres cachés du simulateur (sigma réel, qualité latente) ;
    utilisés seulement pour des diagnostics.
Toutes les positions sont en PIXELS (centres de boîtes), vitesses en px/s.
"""
from __future__ import annotations

from typing import Literal

import numpy as np
from pydantic import BaseModel, Field, model_validator

FEATURE_NAMES = ("score", "w_rel", "h_rel", "u_rel", "v_rel", "sharpness", "brightness")


class OcclusionBlock(BaseModel):
    track: int = Field(ge=0, description="indice de piéton")
    start: int = Field(ge=0)
    length: int = Field(ge=1)


class NoiseConfig(BaseModel):
    kind: Literal["constant", "heteroscedastic"] = "constant"
    sigma_px: float = Field(gt=0, default=4.0)
    # hétéroscédastique : sigma_t = sigma_px * (1 + gain * (1 - q_t)), q_t latent dans [0,1]
    gain: float = Field(ge=0, default=4.0)
    q_ar: float = Field(ge=0, lt=1, default=0.9)  # persistance AR(1) de la qualité latente
    q_noise: float = Field(ge=0, default=0.15)


class SimConfig(BaseModel):
    name: str = "smoke"
    seed: int = 42
    width_px: int = 1242
    height_px: int = 375
    fps: float = 10.0
    n_frames: int = Field(gt=1, default=100)
    n_pedestrians: int = Field(ge=1, default=3)
    speed_px_s: tuple[float, float] = (15.0, 60.0)
    box_h_px: tuple[float, float] = (50.0, 120.0)
    box_aspect: float = 0.4  # largeur = aspect * hauteur
    noise: NoiseConfig = NoiseConfig()
    dropout_rate: float = Field(ge=0, lt=1, default=0.0)
    occlusions: list[OcclusionBlock] = []
    # sauts de mouvement : changements brusques de vitesse
    jump_prob: float = Field(ge=0, le=1, default=0.0)
    jump_speed_px_s: float = 80.0
    # changement lent de vitesse (bruit d'accélération)
    accel_sigma_px_s2: float = 3.0
    false_positive_rate: float = Field(ge=0, default=0.0)  # FP attendus par frame
    crossing: bool = False  # deux piétons se croisent au milieu de la séquence

    @model_validator(mode="after")
    def _check(self) -> SimConfig:
        for b in self.occlusions:
            if b.track >= self.n_pedestrians:
                raise ValueError("occlusion.track hors plage")
        if self.crossing and self.n_pedestrians < 2:
            raise ValueError("crossing exige au moins 2 piétons")
        return self


class Detection(BaseModel):
    detection_id: str
    frame_index: int
    bbox_xyxy_px: tuple[float, float, float, float]
    score: float = Field(ge=0, le=1)
    features: tuple[float, ...]


class Scene(BaseModel):
    """Entrées publiques d'un tracker + horodatages. Aucun champ GT."""

    scene_id: str
    origin: Literal["simulated", "kitti"] = "simulated"
    width_px: int
    height_px: int
    timestamps_s: list[float]
    feature_schema: tuple[str, ...] = FEATURE_NAMES
    detections: list[list[Detection]]  # par frame (liste vide = observation manquante)


class GroundTruth(BaseModel):
    """GT et oracle d'association. Réservé à l'évaluation et au mode diagnostique verrouillé."""

    states: list[list[list[float]]]  # [piéton][frame][u, v, du, dv]
    present: list[list[bool]]  # [piéton][frame]
    occluded: list[list[bool]]  # [piéton][frame] (drapeau d'évaluation)
    boxes_wh: list[list[tuple[float, float]]]  # [piéton][frame]
    oracle_assoc: list[dict[str, int]]  # par frame : detection_id -> indice piéton (-1 = FP)


class Hidden(BaseModel):
    """Paramètres cachés : jamais fournis aux modèles."""

    sigma_px: list[list[float]]  # [piéton][frame] écart-type réel du bruit du centre
    quality: list[list[float]]  # [piéton][frame] qualité latente


class SimOutput(BaseModel):
    config: SimConfig
    scene: Scene
    ground_truth: GroundTruth
    hidden: Hidden

    def states_array(self) -> np.ndarray:
        return np.asarray(self.ground_truth.states, dtype=float)
