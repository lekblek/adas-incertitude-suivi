"""Sous-commandes des phases (phases du protocole)."""
from __future__ import annotations

import argparse
import json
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


def _cmd_detect_kitti(args: argparse.Namespace) -> int:
    import json

    from adas_uncertainty.detector.adapter import TorchvisionFasterRCNN
    from adas_uncertainty.detector.cache import build_cache, iter_frames
    from adas_uncertainty.detector.run import LICENSE_NOTE, PRETRAIN_NOTE

    split = json.loads(Path(args.split).read_text(encoding="utf-8"))["split"]
    seqs = sorted(split["train"] + split["validation"] + split["test"])
    root, out_root = Path(args.root), Path(args.out_root)
    det = None
    for sid in seqs:
        out = out_root / sid
        if (out / "manifest.json").exists():
            print(sid, "déjà détectée (cache conservé)")
            continue
        det = det or TorchvisionFasterRCNN(args.score_threshold, args.device)
        man = build_cache(
            iter_frames(root / "image_02" / sid), det, sid, 10.0, out, license_note=LICENSE_NOTE,
            pretraining_note=PRETRAIN_NOTE, score_threshold=args.score_threshold,
            weights_sha256=det.weights_sha256(), weights_source=det.weights_url, versions=det.versions)
        print(f"{sid}: {man.n_frames} frames, {man.n_detections} détections, sha256={man.detections_sha256}", flush=True)
    return 0


def _cmd_train_kitti(args: argparse.Namespace) -> int:
    from adas_uncertainty.pipeline_kitti import seal_kitti, train_kitti

    res = train_kitti(Path(args.models_root), Path(args.tuned))
    print("seuil dégradé (validation):", res["degraded_score_threshold"], "| réglage:", res["tuned"]["q"],
          res["tuned"]["fixed"], res["tuned"]["confidence"], "| boîtes train/val:", res["n_train_boxes"], res["n_val_boxes"])
    print("NLL val détection par graine:", res["learned_val_nll_detection"])
    seal_kitti(Path(args.models_root), Path(args.tuned), Path(args.protocol))
    print("protocole écrit (à COMMITER avant evaluate-kitti):", args.protocol)
    return 0


def _cmd_evaluate_kitti(args: argparse.Namespace) -> int:
    from adas_uncertainty.pipeline_kitti import evaluate_kitti

    print("run:", evaluate_kitti(Path(args.protocol), args.split, Path(args.out_root), args.confirm_sealed))
    return 0


def _cmd_analyze_kitti(args: argparse.Namespace) -> int:
    from adas_uncertainty.evaluation.analysis_kitti import analyze_kitti

    a = analyze_kitti(Path(args.runs_root) / args.run_id, Path(args.protocol), Path(args.paper_dir))
    for k, v in a["decisions"].items():
        print(k, "->", v["decision"], v.get("reason", ""))
    return 0


def _cmd_train_sim(args: argparse.Namespace) -> int:
    from adas_uncertainty.pipeline_sim import run_pipeline

    res = run_pipeline(Path(args.out_dir), Path(args.tuned))
    print(json.dumps(res["tuned"], indent=1))
    print("checkpoints:", json.dumps(res["checkpoint_sha256"], indent=1))
    return 0


def _cmd_ablations(args: argparse.Namespace) -> int:
    from adas_uncertainty.pipeline_sim import seal_protocol, train_ablations

    train_ablations(Path(args.models_root))
    seal_protocol(Path(args.models_root), Path(args.tuned), Path(args.protocol))
    print(f"ablations entraînées ; protocole écrit -> {args.protocol} (à commiter avant evaluate)")
    return 0


def _cmd_evaluate(args: argparse.Namespace) -> int:
    from adas_uncertainty.evaluation.protocol_eval import evaluate

    d = evaluate(Path(args.config), args.split, Path(args.out_root), args.confirm_sealed)
    print(f"evaluate -> {d}")
    return 0


def _cmd_analyze(args: argparse.Namespace) -> int:
    from adas_uncertainty.evaluation.analysis import analyze

    a = analyze(Path(args.runs_root) / args.run_id, Path(args.paper_dir))
    for k, v in a["decisions"].items():
        print(k, "->", v["decision"])
    return 0


def _cmd_prepare_kitti(args: argparse.Namespace) -> int:
    import json

    from adas_uncertainty.data.kitti import (
        SEQUENCE_IDS,
        KittiError,
        audit,
        load_sequence,
    )

    root = Path(args.root)
    if not root.is_dir():
        print(f"KITTI absent : {root} n'existe pas. Procédure : voir data/README.md "
              "(télécharger image_02 et label_02 du jeu KITTI Tracking, licence non commerciale, "
              "les placer sous data/raw/kitti/training/).")
        return 2
    audits = []
    try:
        for sid in SEQUENCE_IDS:
            audits.append(audit(load_sequence(root, sid)))
    except KittiError as e:
        print(f"Erreur KITTI : {e}")
        return 2
    from adas_uncertainty.data.kitti import split_manifest_v2

    eligible = {a["seq_id"]: a["eligible_tracks_h25_run5"] for a in audits}
    manifest = split_manifest_v2(eligible)
    v2 = Path("configs/protocol/splits_v2.json")
    if not v2.exists():  # le split scellé n'est jamais réécrit
        v2.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"split": manifest, "audit": audits}, indent=2, sort_keys=True), encoding="utf-8")
    for sp, ids in manifest["split"].items():
        if sp.startswith("unused"):
            print("écartées (sans piéton éligible):", ids)
            continue
        el = sum(a["eligible_tracks_h25_run5"] for a in audits if a["seq_id"] in ids)
        print(f"{sp}: {len(ids)} séquences, {el} trajectoires éligibles")
    print("audit écrit :", out)
    return 0


def register(sub: Any) -> None:
    pk = sub.add_parser("prepare-kitti", help="auditer KITTI local et figer le manifeste (sans métrique)")
    pk.add_argument("--root", default="data/raw/kitti/training")
    pk.add_argument("--out", default="data/interim/kitti_audit.json")
    pk.set_defaults(func=_cmd_prepare_kitti)
    an = sub.add_parser("analyze", help="statistiques et figures d'un run d'évaluation")
    an.add_argument("--run-id", required=True)
    an.add_argument("--protocol", default="configs/protocol/experiments_v1.yaml")
    an.add_argument("--runs-root", default="results/runs")
    an.add_argument("--paper-dir", default="paper")
    an.set_defaults(func=_cmd_analyze)
    a = sub.add_parser("train-ablations", help="entraîner les ablations et sceller le protocole")
    a.add_argument("--models-root", default="results/models")
    a.add_argument("--tuned", default="configs/tracking/tuned_v1.yaml")
    a.add_argument("--protocol", default="configs/protocol/experiments_v1.yaml")
    a.set_defaults(func=_cmd_ablations)
    e = sub.add_parser("evaluate", help="évaluer selon le protocole scellé (simulation)")
    e.add_argument("--config", default="configs/protocol/experiments_v1.yaml")
    e.add_argument("--split", choices=["validation", "test"], required=True)
    e.add_argument("--out-root", default="results/runs")
    e.add_argument("--confirm-sealed", action="store_true")
    e.set_defaults(func=_cmd_evaluate)
    t = sub.add_parser("train", help="régler les baselines et entraîner R (simulation, validation seule)")
    t.add_argument("--out-dir", default="results/models/r_v1")
    t.add_argument("--tuned", default="configs/tracking/tuned_v1.yaml")
    t.set_defaults(func=_cmd_train_sim)
    d = sub.add_parser("detect", help="construire le cache de détections d'une séquence")
    d.add_argument("--config", required=True)
    d.set_defaults(func=_cmd_detect)
    dk = sub.add_parser("detect-kitti", help="détecteur figé sur les séquences KITTI du split v2 (cache hashé)")
    dk.add_argument("--root", default="data/raw/kitti/training")
    dk.add_argument("--split", default="configs/protocol/splits_v2.json")
    dk.add_argument("--out-root", default="data/processed/detections/kitti")
    dk.add_argument("--score-threshold", type=float, default=0.3)
    dk.add_argument("--device", default="cuda")
    dk.set_defaults(func=_cmd_detect_kitti)
    tk = sub.add_parser("train-kitti", help="régler (validation) + entraîner (train) + sceller, KITTI v2")
    tk.add_argument("--models-root", default="results/models")
    tk.add_argument("--tuned", default="configs/tracking/tuned_kitti_v1.yaml")
    tk.add_argument("--protocol", default="configs/protocol/experiments_kitti_v1.yaml")
    tk.set_defaults(func=_cmd_train_kitti)
    ek = sub.add_parser("evaluate-kitti", help="évaluer selon le protocole KITTI scellé")
    ek.add_argument("--protocol", default="configs/protocol/experiments_kitti_v1.yaml")
    ek.add_argument("--split", choices=["validation", "test"], required=True)
    ek.add_argument("--out-root", default="results/runs")
    ek.add_argument("--confirm-sealed", action="store_true")
    ek.set_defaults(func=_cmd_evaluate_kitti)
    ak = sub.add_parser("analyze-kitti", help="statistiques H1 d'un run KITTI")
    ak.add_argument("--run-id", required=True)
    ak.add_argument("--protocol", default="configs/protocol/experiments_kitti_v1.yaml")
    ak.add_argument("--runs-root", default="results/runs")
    ak.add_argument("--paper-dir", default="paper")
    ak.set_defaults(func=_cmd_analyze_kitti)
    r = sub.add_parser("run", help="exécuter les filtres sur une scène simulée")
    r.add_argument("--config", required=True, help="YAML d'expérience (configs/tracking/*.yaml)")
    r.add_argument("--out-root", default="results/runs")
    r.set_defaults(func=_cmd_run)
    s = sub.add_parser("plot-scene", help="tracer GT et détections d'une scène simulée")
    s.add_argument("--scene", required=True)
    s.add_argument("--out", required=True)
    s.set_defaults(func=_cmd_plot_scene)
