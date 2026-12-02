"""Évaluation scellée sur simulation (commande ``evaluate``).

Garde-fous : (1) hashes de la config réglée et des checkpoints vérifiés contre le protocole ;
(2) arbre Git propre pour configs/ (le protocole doit être commité = scellé) ; (3) le split
`test` exige --confirm-sealed. Toutes les méthodes reçoivent EXACTEMENT les mêmes scènes.
"""
from __future__ import annotations

import csv
import json
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import torch
import yaml

from adas_uncertainty.common import atomic_write_text, config_hash, sha256_file
from adas_uncertainty.evaluation.basic import evaluate_locked
from adas_uncertainty.evaluation.tracking import online_metrics
from adas_uncertainty.experiments import git_sha, tracker_params
from adas_uncertainty.learning.infer import LearnedR
from adas_uncertainty.sim.generator import generate, observations_hash
from adas_uncertainty.sim.scenarios import presets
from adas_uncertainty.tracking.engine import run_tracker
from adas_uncertainty.tracking.providers import ConfidenceR, FixedR, RProvider

SUBSETS = ("all", "degraded", "normal")


class ProtocolError(RuntimeError):
    pass


def _git_clean(paths: list[str]) -> bool:
    try:
        out = subprocess.check_output(["git", "status", "--porcelain", "--", *paths], text=True)
    except Exception:  # noqa: BLE001
        return False
    return out.strip() == ""


def _verify(proto: dict[str, Any], tuned_path: Path) -> dict[str, Any]:
    if sha256_file(tuned_path) != proto["tuned_config_sha256"]:
        raise ProtocolError("hash de la configuration réglée différent du protocole scellé")
    tuned = yaml.safe_load(tuned_path.read_text(encoding="utf-8"))
    for name, h in {**proto["checkpoint_sha256"], **proto.get("ablation_checkpoint_sha256", {})}.items():
        if sha256_file(Path(proto["checkpoint_paths"][name])) != h:
            raise ProtocolError(f"checkpoint modifié : {name}")
    return tuned


def build_methods(proto: dict[str, Any], tuned: dict[str, Any]) -> dict[str, tuple[RProvider, str, str]]:
    """nom -> (provider, famille, model_seed)."""
    m: dict[str, tuple[RProvider, str, str]] = {
        "fixed": (FixedR(**tuned["fixed"]), "fixed", ""),
        "confidence": (ConfidenceR(**tuned["confidence"]), "confidence", ""),
    }
    for name, path in proto["checkpoint_paths"].items():
        fam = "learned" if name.startswith("model_seed") else "abl_" + name.split("/")[0]
        seed = name.split("seed")[-1].replace(".pt", "")
        m[f"{fam}#{seed}"] = (LearnedR.load(Path(path)), fam, seed)
    return m


def evaluate(protocol_path: Path, split: str, out_root: Path, confirm_sealed: bool = False,
             check_git: bool = True) -> Path:
    proto = yaml.safe_load(protocol_path.read_text(encoding="utf-8"))
    if split not in ("validation", "test"):
        raise ProtocolError("split inconnu")
    if split == "test" and not confirm_sealed:
        raise ProtocolError("split test : confirmer le scellement avec --confirm-sealed")
    if check_git and not _git_clean(["configs"]):
        raise ProtocolError("configs/ contient des modifications non commitées : protocole non scellé")
    tuned_path = Path(proto["tuned_config"])
    tuned = _verify(proto, tuned_path)
    seeds = proto["sim"]["test_seeds"] if split == "test" else proto["sim"]["val_seeds"]
    scen = proto["sim"]["scenarios"]
    params = tracker_params(tuned)
    thr = tuned["degraded_score_threshold"]
    methods = build_methods(proto, tuned)
    rows: list[dict[str, Any]] = []
    obs_hashes: dict[str, str] = {}
    for sc in scen:
        for sd in seeds:
            out = generate(presets(sd)[sc])
            sid = f"{sc}-s{sd}"
            obs_hashes[sid] = observations_hash(out.scene)
            for prov, fam, mseed in methods.values():
                loc = run_tracker(out.scene, prov, params, "locked", out.ground_truth.oracle_assoc)
                met = evaluate_locked(out, loc, thr)
                onl = online_metrics(out, run_tracker(out.scene, prov, params, "online"))
                for sub in SUBSETS:
                    rows.append({"scenario": sc, "seed": sd, "method": fam, "model_seed": mseed,
                                 "subset": sub, **met[sub], **({f"online_{k}": v for k, v in onl.items()}
                                                              if sub == "all" else {})})
    run_id = config_hash({"protocol": proto, "split": split, "tuned": tuned})[:16]
    run_dir = out_root / run_id
    cols = sorted({k for r in rows for k in r})
    lines = [",".join(cols)]
    import io
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    atomic_write_text(run_dir / "raw.csv", buf.getvalue())
    del lines
    manifest = {
        "run_id": run_id, "split": split, "protocol_version": proto["version"],
        "protocol_sha256": sha256_file(protocol_path), "tuned_config_sha256": proto["tuned_config_sha256"],
        "checkpoint_sha256": {**proto["checkpoint_sha256"], **proto.get("ablation_checkpoint_sha256", {})},
        "git_sha": git_sha(), "git_clean_configs": check_git, "observations_hash": obs_hashes,
        "methods": sorted(methods), "seeds": seeds, "scenarios": scen, "n_rows": len(rows),
        "versions": {"python": sys.version.split()[0], "numpy": np.__version__,
                     "torch": torch.__version__, "platform": platform.platform()},
        "status": "succeeded",
        "note": "association locked = oracle de diagnostic ; online = sans GT à l'exécution",
    }
    atomic_write_text(run_dir / "manifest.json", json.dumps(manifest, indent=2, sort_keys=True))
    return run_dir
