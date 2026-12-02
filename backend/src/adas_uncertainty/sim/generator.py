"""Générateur de scènes simulées reproductibles (numpy.random.Generator).

Idée pédagogique : une qualité latente ``q_t`` dans [0,1] (flou, contraste, éloignement…)
pilote à la fois (i) l'écart-type réel du bruit de mesure (caché) et (ii) des indices
observables (score, netteté, luminosité). Un modèle qui lit ces indices PEUT donc
deviner la variance : c'est une hypothèse du simulateur, pas un résultat réel
(doc 01 : scénarios artificiels potentiellement trop favorables).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from adas_uncertainty.common import (
    atomic_write_text,
    canonical_json,
    config_hash,
    sha256_bytes,
)

from .models import (
    Detection,
    GroundTruth,
    Hidden,
    Scene,
    SimConfig,
    SimOutput,
)


def _simulate_motion(cfg: SimConfig, rng: np.random.Generator) -> np.ndarray:
    """Retourne les états vrais [P, T, 4] = (u, v, du, dv) en px et px/s."""
    P, T, dt = cfg.n_pedestrians, cfg.n_frames, 1.0 / cfg.fps
    states = np.zeros((P, T, 4))
    for p in range(P):
        u0 = rng.uniform(0.15, 0.85) * cfg.width_px
        v0 = rng.uniform(0.45, 0.75) * cfg.height_px
        ang = rng.uniform(0, 2 * np.pi)
        sp = rng.uniform(*cfg.speed_px_s)
        states[p, 0] = [u0, v0, sp * np.cos(ang), 0.3 * sp * np.sin(ang)]
    if cfg.crossing:
        # piétons 0 et 1 convergent vers le même point à mi-séquence, depuis deux côtés
        tm = (T // 2) * dt
        meet = np.array([cfg.width_px * 0.5, cfg.height_px * 0.6])
        for p, sign in ((0, -1.0), (1, 1.0)):
            vel = np.array([sign * -45.0, sign * 2.0])
            start = meet - vel * tm
            states[p, 0] = [start[0], start[1], vel[0], vel[1]]
    for t in range(1, T):
        for p in range(P):
            u, v, du, dv = states[p, t - 1]
            if cfg.accel_sigma_px_s2 > 0 and not (cfg.crossing and p < 2):
                du += rng.normal(0, cfg.accel_sigma_px_s2) * dt
                dv += rng.normal(0, 0.3 * cfg.accel_sigma_px_s2) * dt
            if cfg.jump_prob > 0 and rng.random() < cfg.jump_prob:
                a = rng.uniform(0, 2 * np.pi)
                du += cfg.jump_speed_px_s * np.cos(a)
                dv += 0.3 * cfg.jump_speed_px_s * np.sin(a)
            u, v = u + du * dt, v + dv * dt
            # rebond sur les bords de l'image (garde le piéton visible)
            if u < 20 or u > cfg.width_px - 20:
                du = -du
                u = float(np.clip(u, 20, cfg.width_px - 20))
            if v < 20 or v > cfg.height_px - 20:
                dv = -dv
                v = float(np.clip(v, 20, cfg.height_px - 20))
            states[p, t] = [u, v, du, dv]
    return states


def _quality(cfg: SimConfig, rng: np.random.Generator) -> np.ndarray:
    P, T = cfg.n_pedestrians, cfg.n_frames
    q = np.zeros((P, T))
    n = cfg.noise
    for p in range(P):
        x = rng.uniform(0.5, 1.0)
        for t in range(T):
            if n.kind == "heteroscedastic":
                x = n.q_ar * x + (1 - n.q_ar) * 0.7 + n.q_noise * rng.normal() * np.sqrt(1 - n.q_ar**2)
            else:
                x = 0.9  # qualité nominale constante
            q[p, t] = float(np.clip(x, 0.02, 1.0))
    return q


def _features(
    cfg: SimConfig, uc: float, vc: float, w: float, h: float,
    score: float, sharp: float, bright: float,
) -> tuple[float, ...]:
    return (
        score, w / cfg.width_px, h / cfg.height_px,
        uc / cfg.width_px, vc / cfg.height_px, sharp, bright,
    )


def generate(cfg: SimConfig) -> SimOutput:
    rng = np.random.default_rng(cfg.seed)
    P, T = cfg.n_pedestrians, cfg.n_frames
    dt = 1.0 / cfg.fps
    states = _simulate_motion(cfg, rng)
    quality = _quality(cfg, rng)
    heights = rng.uniform(*cfg.box_h_px, size=P)
    widths = heights * cfg.box_aspect

    occluded = np.zeros((P, T), dtype=bool)
    for b in cfg.occlusions:
        occluded[b.track, b.start : b.start + b.length] = True

    if cfg.noise.kind == "constant":
        sigma = np.full((P, T), cfg.noise.sigma_px)
    else:
        sigma = cfg.noise.sigma_px * (1.0 + cfg.noise.gain * (1.0 - quality))

    dets: list[list[Detection]] = []
    assoc: list[dict[str, int]] = []
    for t in range(T):
        frame_dets: list[Detection] = []
        frame_assoc: dict[str, int] = {}
        k = 0
        for p in range(P):
            if occluded[p, t]:
                continue
            if cfg.dropout_rate > 0 and rng.random() < cfg.dropout_rate:
                continue
            u, v = states[p, t, 0], states[p, t, 1]
            eu, ev = rng.normal(0, sigma[p, t], size=2)
            w = widths[p] * (1 + 0.03 * rng.normal())
            h = heights[p] * (1 + 0.03 * rng.normal())
            uc, vc = u + eu, v + ev
            q = quality[p, t]
            score = float(np.clip(0.35 + 0.6 * q + 0.05 * rng.normal(), 0.01, 0.99))
            sharp = float(np.clip(q + 0.08 * rng.normal(), 0.0, 1.0))
            bright = float(np.clip(0.5 + 0.3 * (q - 0.7) + 0.1 * rng.normal(), 0.0, 1.0))
            did = f"{cfg.name}-s{cfg.seed}-f{t:04d}-d{k:02d}"
            frame_dets.append(Detection(
                detection_id=did, frame_index=t,
                bbox_xyxy_px=(uc - w / 2, vc - h / 2, uc + w / 2, vc + h / 2),
                score=score, features=_features(cfg, uc, vc, w, h, score, sharp, bright),
            ))
            frame_assoc[did] = p
            k += 1
        n_fp = int(rng.poisson(cfg.false_positive_rate)) if cfg.false_positive_rate > 0 else 0
        for _ in range(n_fp):
            h = rng.uniform(*cfg.box_h_px)
            w = h * cfg.box_aspect
            uc = rng.uniform(0.05, 0.95) * cfg.width_px
            vc = rng.uniform(0.3, 0.9) * cfg.height_px
            score = float(np.clip(rng.beta(2, 5), 0.01, 0.99))
            sharp = float(rng.uniform(0.2, 0.9))
            bright = float(rng.uniform(0.2, 0.8))
            did = f"{cfg.name}-s{cfg.seed}-f{t:04d}-d{k:02d}"
            frame_dets.append(Detection(
                detection_id=did, frame_index=t,
                bbox_xyxy_px=(uc - w / 2, vc - h / 2, uc + w / 2, vc + h / 2),
                score=score, features=_features(cfg, uc, vc, w, h, score, sharp, bright),
            ))
            frame_assoc[did] = -1
            k += 1
        dets.append(frame_dets)
        assoc.append(frame_assoc)

    scene = Scene(
        scene_id=f"{cfg.name}-s{cfg.seed}", width_px=cfg.width_px, height_px=cfg.height_px,
        timestamps_s=[round(t * dt, 9) for t in range(T)], detections=dets,
    )
    gt = GroundTruth(
        states=states.tolist(), present=np.ones((P, T), dtype=bool).tolist(),
        occluded=occluded.tolist(),
        boxes_wh=[[(float(widths[p]), float(heights[p]))] * T for p in range(P)],
        oracle_assoc=assoc,
    )
    hidden = Hidden(sigma_px=sigma.tolist(), quality=quality.tolist())
    return SimOutput(config=cfg, scene=scene, ground_truth=gt, hidden=hidden)


def observations_hash(scene: Scene) -> str:
    """Hash des observations publiques (sérialisation canonique)."""
    return sha256_bytes(canonical_json(scene.model_dump(mode="json")).encode("utf-8"))


def write_scene(out: SimOutput, directory: Path) -> dict[str, str]:
    """Écrit scene.json (public), ground_truth.json, hidden.json, manifest.json."""
    directory.mkdir(parents=True, exist_ok=True)
    files = {
        "scene.json": out.scene.model_dump(mode="json"),
        "ground_truth.json": out.ground_truth.model_dump(mode="json"),
        "hidden.json": out.hidden.model_dump(mode="json"),
    }
    hashes: dict[str, str] = {}
    for name, obj in files.items():
        text = canonical_json(obj)
        atomic_write_text(directory / name, text)
        hashes[name] = sha256_bytes(text.encode("utf-8"))
    manifest = {
        "scene_id": out.scene.scene_id,
        "config": out.config.model_dump(mode="json"),
        "config_hash": config_hash(out.config.model_dump(mode="json")),
        "observations_hash": observations_hash(out.scene),
        "file_hashes": hashes,
        "n_frames": out.config.n_frames,
        "n_detections": sum(len(d) for d in out.scene.detections),
        "units": {"position": "px", "velocity": "px/s", "time": "s"},
    }
    atomic_write_text(directory / "manifest.json", json.dumps(manifest, indent=2, sort_keys=True))
    return hashes


def load_scene(directory: Path) -> SimOutput:
    cfg = SimConfig.model_validate(json.loads((directory / "manifest.json").read_text())["config"])
    return SimOutput(
        config=cfg,
        scene=Scene.model_validate_json((directory / "scene.json").read_text()),
        ground_truth=GroundTruth.model_validate_json((directory / "ground_truth.json").read_text()),
        hidden=Hidden.model_validate_json((directory / "hidden.json").read_text()),
    )
