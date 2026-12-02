"""Exporte les tableaux du manuscrit (Markdown, FR/EN) et les valeurs {{clé}} en JSON ; copie les points de contrôle principaux + SHA-256."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_values import tables, values
from pubdata import ROOT, load

PUB = ROOT / "publication"


def main() -> None:
    d = load()
    out = PUB / "tables"
    out.mkdir(exist_ok=True)
    for lang in ("fr", "en"):
        for k, v in tables(d, lang).items():
            (out / f"{k}_{lang}.md").write_text(v + "\n", encoding="utf-8")
        (out / f"values_{lang}.json").write_text(json.dumps(values(d, lang), ensure_ascii=False, indent=1), encoding="utf-8")
    ck = PUB / "supplementary-materials/checkpoints"
    ck.mkdir(parents=True, exist_ok=True)
    lines = []
    for run in ("r_v1", "kitti_v1"):
        for f in sorted((ROOT / "results/models" / run).glob("model_seed*.pt")):
            dst = ck / f"{run}_{f.name}"
            shutil.copy2(f, dst)
            lines.append(f"{hashlib.sha256(dst.read_bytes()).hexdigest()}  {dst.name}")
    (ck / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(len(lines), "checkpoints copiés")


if __name__ == "__main__":
    main()
