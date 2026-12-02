"""Enregistrement des sous-commandes ajoutées par les phases suivantes."""
from __future__ import annotations

from typing import Any


def register(sub: Any) -> None:
    """Chaque phase ajoute ici son sous-parseur (run, detect, train, evaluate...)."""
    from adas_uncertainty import cli_phase_cmds

    cli_phase_cmds.register(sub)
