"""Point d'entrée CLI : ``python -m adas_uncertainty.cli <commande>``."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _cmd_simulate(args: argparse.Namespace) -> int:
    from adas_uncertainty.sim.generator import generate, write_scene
    from adas_uncertainty.sim.scenarios import load_config

    cfg = load_config(Path(args.config))
    if args.seed is not None:
        cfg = cfg.model_copy(update={"seed": args.seed})
    out = generate(cfg)
    hashes = write_scene(out, Path(args.out))
    print(f"scène {out.scene.scene_id} -> {args.out}")
    for k, v in hashes.items():
        print(f"  {k}: {v}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="adas_uncertainty.cli")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("simulate", help="générer une scène simulée")
    s.add_argument("--config", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--seed", type=int, default=None)
    s.set_defaults(func=_cmd_simulate)
    from adas_uncertainty import cli_ext

    cli_ext.register(sub)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
