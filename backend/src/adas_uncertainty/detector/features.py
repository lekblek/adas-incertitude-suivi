"""Indices de qualité CAUSAUX calculés sur l'image courante et la boîte détectée.

Aucune GT, aucune image future (doc 05). Schéma identique à celui du simulateur
(`FEATURE_NAMES`) pour que le MLP soit appliqué de la même manière.
  sharpness  = 1 - exp(-Var(Laplacien du crop gris)/SHARP_SCALE)  dans [0,1)
  brightness = moyenne du crop gris / 255                         dans [0,1]
Un crop vide ou hors image lève une erreur explicite (pas de valeur inventée).
"""
from __future__ import annotations

import math

import cv2
import numpy as np

SHARP_SCALE = 100.0  # échelle fixée a priori (variance du Laplacien typique d'un crop net ~100+)


def crop_gray(image_rgb: np.ndarray, bbox: tuple[float, float, float, float]) -> np.ndarray:
    h, w = image_rgb.shape[:2]
    x1, y1 = max(0, math.floor(bbox[0])), max(0, math.floor(bbox[1]))
    x2, y2 = min(w, math.ceil(bbox[2])), min(h, math.ceil(bbox[3]))
    if x2 - x1 < 3 or y2 - y1 < 3:
        raise ValueError(f"crop trop petit ou hors image : {bbox}")
    return cv2.cvtColor(image_rgb[y1:y2, x1:x2], cv2.COLOR_RGB2GRAY)


def compute_features(
    image_rgb: np.ndarray, bbox: tuple[float, float, float, float], score: float
) -> tuple[float, ...]:
    if not (0.0 <= score <= 1.0) or not math.isfinite(score):
        raise ValueError(f"score invalide : {score}")
    H, W = image_rgb.shape[:2]
    g = crop_gray(image_rgb, bbox)
    var_lap = float(cv2.Laplacian(g, cv2.CV_64F).var())
    sharp = 1.0 - math.exp(-var_lap / SHARP_SCALE)
    bright = float(g.mean()) / 255.0
    x1, y1, x2, y2 = bbox
    return (
        score, (x2 - x1) / W, (y2 - y1) / H, ((x1 + x2) / 2) / W, ((y1 + y2) / 2) / H,
        float(sharp), float(bright),
    )
