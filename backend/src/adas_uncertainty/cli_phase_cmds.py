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


def register(sub: Any) -> None:
    s = sub.add_parser("plot-scene", help="tracer GT et détections d'une scène simulée")
    s.add_argument("--scene", required=True)
    s.add_argument("--out", required=True)
    s.set_defaults(func=_cmd_plot_scene)
