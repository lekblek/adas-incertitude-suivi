"""KITTI Tracking : lecture des labels, split scellé 12/4/5, audit des effectifs.

Format label_02/<seq>.txt (une ligne par objet) :
  frame track_id type truncated occluded alpha x1 y1 x2 y2 h w l x y z rotation_y
Boîtes 0-basées en pixels (x2, y2 = coordonnées du coin bas-droit). Occlusion : 0 visible,
1 partiellement, 2 fortement, 3 inconnu. Cadence documentée : 10 Hz (pas d'horodatages dans
les images de tracking : `dt` = 0,1 s identique pour toutes les méthodes, hypothèse A05).
Rien n'est téléchargé ici ; les fichiers viennent de data/raw/kitti/ (hors Git).
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

SEQUENCE_IDS = [f"{i:04d}" for i in range(21)]  # 21 séquences d'entraînement annotées
SPLIT_SEED = 20261202
FPS = 10.0
OCCLUDED_MIN_LEVEL = 2  # « fortement occulté » ou inconnu = dégradé (fixé avant toute donnée)


def compute_split(ids: list[str] = SEQUENCE_IDS, seed: int = SPLIT_SEED) -> dict[str, list[str]]:
    """Tri par sha256("<seed>:<id>") : 5 premiers = test, 4 suivants = validation, 12 = train.

    N'utilise AUCUNE annotation ni image : seulement les identifiants (doc 09).
    """
    ranked = sorted(ids, key=lambda i: hashlib.sha256(f"{seed}:{i}".encode()).hexdigest())
    return {"test": sorted(ranked[:5]), "validation": sorted(ranked[5:9]), "train": sorted(ranked[9:])}


def split_manifest() -> dict:
    split = compute_split()
    body = {"version": "splits_v1", "seed": SPLIT_SEED, "rule": "sha256('<seed>:<id>') croissant : 5 test, 4 validation, 12 train",
            "sequence_ids": SEQUENCE_IDS, "split": split,
            "dev_subset": sorted(split["train"])[:2],
            "dev_subset_note": "deux premières séquences d'entraînement par identifiant : smoke tests uniquement"}
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    return body


HEAVY_MIN_TRACKS = 9  # séquence « riche » : >= 9 trajectoires éligibles (seuil fixé avant le tirage)


def compute_split_v2(eligible: dict[str, int], seed: int = SPLIT_SEED) -> dict[str, list[str]]:
    """Split v2 (amendement pré-résultat du 2026-12-02), fondé sur des COMPTAGES d'audit uniquement.

    Séquences sans trajectoire éligible : écartées (inutilisables). Les autres sont stratifiées en
    « riches » (>= 9 trajectoires) et « légères » ; dans chaque strate, tri par sha256("v2:<seed>:<id>").
    Riches (5) : 2 test, 1 validation, 2 train. Légères (10) : 3 test, 2 validation, 5 train.
    """
    used = sorted(i for i, n in eligible.items() if n > 0)
    key = lambda i: hashlib.sha256(f"v2:{seed}:{i}".encode()).hexdigest()
    heavy = sorted((i for i in used if eligible[i] >= HEAVY_MIN_TRACKS), key=key)
    light = sorted((i for i in used if eligible[i] < HEAVY_MIN_TRACKS), key=key)
    if len(heavy) != 5 or len(light) != 10:
        raise KittiError(f"strates inattendues : {len(heavy)} riches, {len(light)} légères (attendu 5 et 10)")
    return {
        "test": sorted(heavy[:2] + light[:3]),
        "validation": sorted(heavy[2:3] + light[3:5]),
        "train": sorted(heavy[3:] + light[5:]),
        "unused_no_eligible_pedestrian": sorted(i for i in eligible if eligible[i] == 0),
    }


def split_manifest_v2(eligible: dict[str, int]) -> dict:
    split = compute_split_v2(eligible)
    body = {"version": "splits_v2", "supersedes": "splits_v1", "seed": SPLIT_SEED,
            "reason": "splits_v1 donnait 4 séquences de test utilisables (0018 sans piéton, 0019 = 62/76 trajectoires) "
                      "et 23 trajectoires d'entraînement ; amendement avant toute métrique de méthode, fondé sur des comptages",
            "eligible_counts": {k: eligible[k] for k in sorted(eligible)}, "heavy_min_tracks": HEAVY_MIN_TRACKS,
            "split": split, "dev_subset": sorted(split["train"])[:2]}
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    return body


@dataclass
class GtBox:
    frame: int
    box: tuple[float, float, float, float]
    occluded: int
    truncated: float


@dataclass
class KittiSequence:
    seq_id: str
    n_frames: int
    width_px: int
    height_px: int
    pedestrians: dict[int, list[GtBox]] = field(default_factory=dict)  # track_id -> boîtes
    dontcare: dict[int, list[tuple[float, float, float, float]]] = field(default_factory=dict)
    other_class_counts: dict[str, int] = field(default_factory=dict)


class KittiError(RuntimeError):
    pass


def parse_labels(path: Path) -> tuple[dict[int, list[GtBox]], dict[int, list[tuple[float, float, float, float]]], dict[str, int], int]:
    peds: dict[int, list[GtBox]] = defaultdict(list)
    dc: dict[int, list[tuple[float, float, float, float]]] = defaultdict(list)
    others: dict[str, int] = defaultdict(int)
    last = -1
    for ln, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        p = line.split()
        if not p:
            continue
        if len(p) < 17:
            raise KittiError(f"{path}:{ln}: {len(p)} champs au lieu de 17")
        frame, tid, typ = int(p[0]), int(p[1]), p[2]
        last = max(last, frame)
        box = (float(p[6]), float(p[7]), float(p[8]), float(p[9]))
        if typ == "DontCare":
            dc[frame].append(box)
        elif typ == "Pedestrian":
            peds[tid].append(GtBox(frame, box, int(p[4]), float(p[3])))
        else:
            others[typ] += 1
    return dict(peds), dict(dc), dict(others), last


def load_sequence(root: Path, seq_id: str) -> KittiSequence:
    """root = data/raw/kitti/training ; images image_02/<seq>/, labels label_02/<seq>.txt."""
    from PIL import Image

    lab = root / "label_02" / f"{seq_id}.txt"
    img_dir = root / "image_02" / seq_id
    if not lab.exists() or not img_dir.is_dir():
        raise KittiError(
            f"séquence {seq_id} introuvable sous {root} (attendu : label_02/{seq_id}.txt et image_02/{seq_id}/)")
    imgs = sorted(p for p in img_dir.iterdir() if p.suffix.lower() in {".png", ".jpg"})
    if not imgs:
        raise KittiError(f"aucune image dans {img_dir}")
    with Image.open(imgs[0]) as im:
        w, h = im.size
    peds, dc, others, last = parse_labels(lab)
    if last >= len(imgs):
        raise KittiError(f"{seq_id}: label frame {last} >= nombre d'images {len(imgs)}")
    return KittiSequence(seq_id, len(imgs), w, h, peds, dc, others)


def audit(seq: KittiSequence) -> dict:
    """Effectifs et anomalies d'une séquence (aucune métrique de méthode)."""
    tracks = seq.pedestrians
    n_boxes = sum(len(v) for v in tracks.values())
    heights = [b.box[3] - b.box[1] for v in tracks.values() for b in v]
    dup = sum(len(v) - len({b.frame for b in v}) for v in tracks.values())
    outside = sum(1 for v in tracks.values() for b in v
                  if b.box[0] < 0 or b.box[1] < 0 or b.box[2] > seq.width_px or b.box[3] > seq.height_px)
    occ = defaultdict(int)
    for v in tracks.values():
        for b in v:
            occ[b.occluded] += 1
    eligible_tracks = 0
    for v in tracks.values():
        fr = sorted(b.frame for b in v if b.box[3] - b.box[1] >= 25)
        run = best = 0
        prev = None
        for f in fr:
            run = run + 1 if prev is not None and f == prev + 1 else 1
            best = max(best, run)
            prev = f
        eligible_tracks += best >= 5
    return {"seq_id": seq.seq_id, "n_frames": seq.n_frames, "image_px": [seq.width_px, seq.height_px],
            "n_pedestrian_tracks": len(tracks), "n_pedestrian_boxes": n_boxes,
            "eligible_tracks_h25_run5": eligible_tracks,
            "min_height_px": min(heights) if heights else None,
            "duplicate_track_frame_pairs": dup, "boxes_outside_image": outside,
            "occlusion_level_counts": dict(occ), "dontcare_boxes": sum(len(v) for v in seq.dontcare.values()),
            "other_classes": seq.other_class_counts}
