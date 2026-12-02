"""Logique applicative de l'API : résolution de scènes, exécuteur local à un seul run actif.

Aucun chemin n'est jamais reçu du client : seuls des identifiants validés par regex sont utilisés.
"""
from __future__ import annotations

import json
import re
import threading
import traceback
from pathlib import Path
from typing import Any

from adas_uncertainty.common import atomic_write_text, canonical_json, config_hash
from adas_uncertainty.experiments import execute
from adas_uncertainty.sim.generator import generate
from adas_uncertainty.sim.models import NoiseConfig, OcclusionBlock, SimConfig, SimOutput
from adas_uncertainty.sim.scenarios import SEEDS, presets

from .schemas import ExperimentConfigIn

RUN_ID_RE = re.compile(r"^[0-9a-f]{16}$")
SCENE_ID_RE = re.compile(r"^[a-z0-9_]+-s\d{1,10}$")

def _default_experiment() -> dict[str, Any]:
    """Réglages figés sur validation (configs/tracking/tuned_v1.yaml) s'ils existent, sinon valeurs de repli."""
    import os

    import yaml

    p = Path(os.environ.get("ADAS_TUNED", "configs/tracking/tuned_v1.yaml"))
    if p.exists():
        t = yaml.safe_load(p.read_text(encoding="utf-8"))
        return {k: t[k] for k in ("fixed", "confidence", "tracker", "degraded_score_threshold")}
    return {
        "fixed": {"sigma_px": 4.0}, "confidence": {"sigma_px": 3.0, "gain": 2.0},
        "tracker": {"kalman": {"q": 30.0, "p0_std": [10.0, 10.0, 30.0, 30.0]}, "max_gap": 5},
        "degraded_score_threshold": 0.6,
    }


DEFAULT_EXPERIMENT = _default_experiment()


class ApiError(Exception):
    def __init__(self, status: int, detail: str) -> None:
        self.status, self.detail = status, detail


def list_scene_ids() -> list[str]:
    return [f"{k}-s{s}" for k in presets() if k != "smoke" for s in SEEDS]


def resolve_scene(scene_id: str) -> SimOutput:
    if not SCENE_ID_RE.match(scene_id):
        raise ApiError(404, "scène inconnue")
    name, seed = scene_id.rsplit("-s", 1)
    cfgs = presets(int(seed))
    if name not in cfgs or int(seed) not in SEEDS:
        raise ApiError(404, "scène inconnue")
    return generate(cfgs[name])


def sim_config_from_overrides(o: Any, seed: int) -> SimConfig:
    occ = [OcclusionBlock(track=0, start=o.occlusion_frames[0], length=o.occlusion_frames[1])] \
        if o.occlusion_frames else []
    try:
        return SimConfig(
            name="custom", seed=seed, n_frames=o.n_frames, n_pedestrians=o.n_pedestrians,
            noise=NoiseConfig(kind=o.noise_kind, sigma_px=o.noise_sigma_px),
            dropout_rate=o.dropout_rate, occlusions=occ, jump_prob=o.jump_prob,
            false_positive_rate=o.false_positive_rate, crossing=o.crossing,
        )
    except ValueError as e:
        raise ApiError(422, str(e)) from e


class RunManager:
    """Un seul run actif ; états queued/running/succeeded/failed persistés (status.json)."""

    def __init__(self, root: Path, learned_checkpoint: Path | None = None) -> None:
        self.root = root
        self.learned_checkpoint = learned_checkpoint
        self._lock = threading.Lock()
        self._active: str | None = None
        root.mkdir(parents=True, exist_ok=True)

    # --- état
    def _status_path(self, run_id: str) -> Path:
        return self.root / run_id / "status.json"

    def get_status(self, run_id: str) -> dict[str, Any]:
        if not RUN_ID_RE.match(run_id):
            raise ApiError(404, "run inconnu")
        p = self._status_path(run_id)
        if not p.exists():
            raise ApiError(404, "run inconnu")
        return json.loads(p.read_text(encoding="utf-8"))

    def _set(self, run_id: str, status: str, error: str | None = None) -> None:
        atomic_write_text(self._status_path(run_id),
                          json.dumps({"run_id": run_id, "status": status, "error": error}))

    # --- soumission
    def build(self, cfg: ExperimentConfigIn) -> tuple[list[SimOutput], dict[str, Any], list[dict[str, Any]]]:
        if "learned" in cfg.methods and not (self.learned_checkpoint and self.learned_checkpoint.exists()):
            raise ApiError(409, "méthode « learned » indisponible : aucun checkpoint entraîné")
        if cfg.detector_manifest_id is not None:
            raise ApiError(409, "origin simulated incompatible avec detector_manifest_id")
        if cfg.scene_ids is not None:
            outs = [resolve_scene(s) for s in cfg.scene_ids]
        else:
            assert cfg.scenario is not None
            outs = [generate(sim_config_from_overrides(cfg.scenario, cfg.seed))]
        exp: dict[str, Any] = {**DEFAULT_EXPERIMENT, "methods": list(cfg.methods),
                               "run_online": cfg.association_mode == "online" or True,
                               "association_mode": cfg.association_mode,
                               "protocol_version": cfg.protocol_version}
        if "learned" in cfg.methods and self.learned_checkpoint:
            exp["learned"] = {"checkpoint": str(self.learned_checkpoint)}
        return outs, exp, [o.config.model_dump(mode="json") for o in outs]

    def submit(self, cfg: ExperimentConfigIn) -> dict[str, Any]:
        outs, exp, sims = self.build(cfg)
        run_id = config_hash({"experiment": exp, "simulations": sims})[:16]
        with self._lock:
            if (self.root / run_id / "status.json").exists():
                st = self.get_status(run_id)
                if st["status"] in ("succeeded", "queued", "running"):
                    return st  # idempotent : même config => même run
            if self._active is not None:
                raise ApiError(429, "un run est déjà actif")
            self._active = run_id
            self._set(run_id, "queued")
        threading.Thread(target=self._work, args=(run_id, outs, exp, sims), daemon=True).start()
        return {"run_id": run_id, "status": "queued", "error": None}

    def _work(self, run_id: str, outs: list[SimOutput], exp: dict[str, Any],
              sims: list[dict[str, Any]]) -> None:
        try:
            self._set(run_id, "running")
            run_dir = execute(outs, exp, sims, self.root)
            assert run_dir.name == run_id
            self._set(run_id, "succeeded")
        except Exception as e:  # noqa: BLE001 - toute erreur devient un état failed traçable
            traceback.print_exc()
            self._set(run_id, "failed", f"{type(e).__name__}: {e}")
        finally:
            with self._lock:
                self._active = None

    def wait_idle(self, timeout: float = 60.0) -> None:
        import time

        t0 = time.time()
        while self._active is not None and time.time() - t0 < timeout:
            time.sleep(0.05)

    # --- lecture
    def run_dir_done(self, run_id: str) -> Path:
        st = self.get_status(run_id)
        if st["status"] != "succeeded":
            raise ApiError(409, f"run non terminé ({st['status']})")
        return self.root / run_id

    def config_of(self, run_id: str) -> str:
        return canonical_json(json.loads((self.root / run_id / "config.json").read_text(encoding="utf-8")))
