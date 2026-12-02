"""Sous-commandes des phases (voir docs/14)."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any


def _cmd_plot_scene(args: argparse.Namespace) -> int:
    from adas_uncertainty.sim.generator import load_scene
    from adas_uncertainty.sim.viz import plot_scene

    out = load_scene(Path(args.scene))
    plot_scene(out, Path(args.out))
    print(f"figure -> {args.out}")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    from adas_uncertainty.experiments import run_from_config

    run_dir = run_from_config(Path(args.config), Path(args.out_root))
    print(f"run -> {run_dir}")
    return 0


def _cmd_detect(args: argparse.Namespace) -> int:
    from adas_uncertainty.detector.run import detect_from_config

    man = detect_from_config(Path(args.config))
    print(f"cache {man.sequence_id}: {man.n_frames} frames, {man.n_detections} détections, "
          f"sha256={man.detections_sha256}")
    return 0


def register(sub: Any) -> None:
    d = sub.add_parser("detect", help="construire le cache de détections d'une séquence")
    d.add_argument("--config", required=True)
    d.set_defaults(func=_cmd_detect)
    r = sub.add_parser("run", help="exécuter les filtres sur une scène simulée")
    r.add_argument("--config", required=True, help="YAML d'expérience (configs/tracking/*.yaml)")
    r.add_argument("--out-root", default="results/runs")
    r.set_defaults(func=_cmd_run)
    s = sub.add_parser("plot-scene", help="tracer GT et détections d'une scène simulée")
    s.add_argument("--scene", required=True)
    s.add_argument("--out", required=True)
    s.set_defaults(func=_cmd_plot_scene)
