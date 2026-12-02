"""Entraînement du MLP de covariance : NLL gaussienne, arrêt anticipé sur validation.

La perte est moyennée PAR SÉQUENCE puis entre séquences (doc 05) pour que les longues
séquences ne dominent pas. Le jeu test n'est jamais lu ici.
"""
from __future__ import annotations

import json
import random
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import torch

from adas_uncertainty.common import canonical_json, sha256_file

from .dataset import SeqData
from .features import Normalizer
from .network import CovarianceNet, gaussian_nll, residual_bounds


@dataclass
class TrainConfig:
    hidden: int = 32
    lr: float = 1e-3
    weight_decay: float = 1e-4
    max_epochs: int = 300
    patience: int = 25
    seed: int = 11
    device: str = "auto"  # "auto" = cuda si disponible, sinon cpu
    features: tuple[str, ...] = ("score", "w_rel", "h_rel", "u_rel", "v_rel", "sharpness", "brightness")


def _set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True, warn_only=True)


class _Packed:
    """Séquences concaténées sur le device : perte = moyenne des moyennes PAR SÉQUENCE."""

    def __init__(self, seqs: Sequence[tuple[np.ndarray, np.ndarray]], device: torch.device) -> None:
        keep = [(x, e) for x, e in seqs if len(x)]
        self.X = torch.tensor(np.concatenate([x for x, _ in keep]), dtype=torch.float32, device=device)
        self.E = torch.tensor(np.concatenate([e for _, e in keep]), dtype=torch.float32, device=device)
        ids = np.concatenate([np.full(len(x), i) for i, (x, _) in enumerate(keep)])
        self.seg = torch.tensor(ids, dtype=torch.long, device=device)
        self.counts = torch.tensor([len(x) for x, _ in keep], dtype=torch.float32, device=device)

    def loss(self, net: CovarianceNet) -> torch.Tensor:
        per = gaussian_nll(net(self.X), self.E)
        sums = torch.zeros(len(self.counts), device=per.device).index_add(0, self.seg, per)
        return (sums / self.counts).mean()


def train_model(train: Sequence[SeqData], val: Sequence[SeqData], cfg: TrainConfig,
                out_dir: Path) -> dict:
    _set_seed(cfg.seed)
    norm = Normalizer.fit(np.concatenate([s.X for s in train]))
    rmin, rmax = residual_bounds(np.concatenate([s.E for s in train]))

    device = torch.device("cuda" if cfg.device == "auto" and torch.cuda.is_available()
                          else ("cpu" if cfg.device == "auto" else cfg.device))
    tr = _Packed([(norm(s.X), s.E) for s in train], device)
    va = _Packed([(norm(s.X), s.E) for s in val], device)
    net = CovarianceNet(tr.X.shape[1], rmin, rmax, cfg.hidden).to(device)
    opt = torch.optim.Adam(net.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    best, best_state, bad = float("inf"), None, 0
    curve: list[dict[str, float]] = []
    for ep in range(cfg.max_epochs):
        net.train()
        opt.zero_grad()
        loss = tr.loss(net)
        if not torch.isfinite(loss):
            raise FloatingPointError("perte d'entraînement non finie")
        loss.backward()
        for p in net.parameters():
            if p.grad is not None and not torch.all(torch.isfinite(p.grad)):
                raise FloatingPointError("gradient non fini")
        opt.step()
        net.eval()
        with torch.no_grad():
            v = float(va.loss(net))
        curve.append({"epoch": ep, "train_nll": float(loss.detach()), "val_nll": v})
        if v < best - 1e-6:
            best, bad = v, 0
            best_state = {k: t.detach().cpu().clone() for k, t in net.state_dict().items()}
        else:
            bad += 1
            if bad >= cfg.patience:
                break
    assert best_state is not None
    net.load_state_dict(best_state)
    net.cpu()  # checkpoints toujours sauvegardés sur CPU (inférence indépendante du GPU)
    out_dir.mkdir(parents=True, exist_ok=True)
    ckpt = {
        "state_dict": net.state_dict(), "mean": norm.mean, "std": norm.std, "rmin": rmin, "rmax": rmax,
        "features": list(cfg.features), "hidden": cfg.hidden, "seed": cfg.seed,
        "best_val_nll": best, "epochs_run": len(curve),
        "train_sequences": [s.seq_id for s in train], "val_sequences": [s.seq_id for s in val],
        "exclusions_train": {s.seq_id: s.excluded for s in train},
    }
    path = out_dir / f"model_seed{cfg.seed}.pt"
    torch.save(ckpt, path)
    meta = {"config": asdict(cfg), "best_val_nll": best, "epochs_run": len(curve),
            "rmin": rmin.tolist(), "rmax": rmax.tolist(), "sha256": sha256_file(path),
            "torch": torch.__version__, "device": str(device), "curve": curve}
    (out_dir / f"model_seed{cfg.seed}.json").write_text(canonical_json(meta), encoding="utf-8")
    return json.loads(canonical_json({k: v for k, v in meta.items() if k != "curve"}))
