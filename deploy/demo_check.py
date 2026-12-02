"""Vérifie la démo locale de bout en bout contre une API déjà lancée (127.0.0.1:8000) + audit du dépôt."""
from __future__ import annotations

import io
import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.request
import zipfile

BASE = "http://127.0.0.1:8000/api/v1"


def call(path: str, body: dict | None = None):
    req = urllib.request.Request(BASE + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return r.status, raw
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def main() -> int:
    bad = []

    def check(name: str, ok: bool, info: str = "") -> None:
        print("OK  " if ok else "FAIL", name, info)
        if not ok:
            bad.append(name)

    s, raw = call("/health")
    check("health", s == 200, raw.decode()[:80])
    cfg = {"methods": ["fixed", "confidence", "learned"], "seed": 4242,
           "scenario": {"n_frames": 120, "n_pedestrians": 3, "dropout_rate": 0.1, "occlusion_frames": [40, 10]}}
    s, raw = call("/experiments", cfg)
    check("création run 202", s == 202, str(s))
    run_id = json.loads(raw)["run_id"]
    for _ in range(300):
        st = json.loads(call(f"/experiments/{run_id}")[1])["status"]
        if st in ("succeeded", "failed"):
            break
        time.sleep(0.2)
    check("run réussi", st == "succeeded", st)
    s, raw = call(f"/experiments/{run_id}/export")
    z = zipfile.ZipFile(io.BytesIO(raw))
    names = z.namelist()
    check("export zip", s == 200 and any("manifest" in n for n in names), ", ".join(names))
    check("export sans média tiers", not any(n.lower().endswith((".png", ".jpg", ".mp4")) for n in names))
    s, raw = call("/experiments", {**cfg, "scenario": {**cfg["scenario"], "n_frames": 100000}})
    check("limite de taille refusée (422)", s == 422, str(s))
    s, _ = call("/experiments", {"methods": ["fixed"], "scene_ids": ["../../etc/passwd"]})
    check("chemin arbitraire refusé", s in (404, 422), str(s))
    # audit dépôt : médias tiers et secrets dans les fichiers suivis par Git
    files = subprocess.check_output(["git", "ls-files"], text=True).splitlines()
    # autorisés : figures générées (paper/ et publication/), rendus de pages du manuscrit, et les 10 checkpoints
    # de ~10 Ko du matériel supplémentaire (jamais d'image ni de poids tiers)
    ok_png = ("paper/figures/", "publication/figures/png/", "publication/reviews/pages/")
    ok_pt = "publication/supplementary-materials/checkpoints/"
    media = [f for f in files if (re.search(r"\.(jpg|jpeg|mp4|avi|zip|pth)$", f, re.IGNORECASE))
             or (f.lower().endswith(".pt") and not f.startswith(ok_pt))
             or (f.lower().endswith(".png") and not f.startswith(ok_png))]
    check("aucun média/poids/archive suivi par Git (hors figures générées)", not media, str(media))
    pat = re.compile(r"(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}", re.IGNORECASE)
    leaks = []
    for f in files:
        if f.endswith((".py", ".ts", ".yaml", ".yml", ".json", ".md", ".ps1", ".env")) and "package-lock" not in f:
            try:
                txt = pathlib.Path(f).read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if pat.search(txt):
                leaks.append(f)
    check("aucun motif de secret dans les fichiers suivis", not leaks, str(leaks))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
