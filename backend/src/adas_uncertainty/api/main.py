"""Application FastAPI v1. Aucune logique scientifique ici : elle vit dans le moteur Python."""
from __future__ import annotations

import io
import json
import math
import os
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

import adas_uncertainty
from adas_uncertainty.sim.generator import generate
from adas_uncertainty.sim.models import SimConfig
from adas_uncertainty.tracking.kalman import CHI2_2_95

from .schemas import (
    Ellipse95,
    ExperimentConfigIn,
    FrameOut,
    Health,
    ObservationOut,
    Page,
    SceneSummary,
    TrackStateOut,
)
from .service import RUN_ID_RE, ApiError, RunManager, list_scene_ids, resolve_scene

PAGE_MAX = 500


def _ellipse(P: list[list[float]]) -> Ellipse95:
    w, V = np.linalg.eigh(np.array(P)[:2, :2])
    k = math.sqrt(CHI2_2_95)
    return Ellipse95(semi_major_px=float(k * math.sqrt(max(w[1], 0))),
                     semi_minor_px=float(k * math.sqrt(max(w[0], 0))),
                     angle_deg=float(np.degrees(np.arctan2(V[1, 1], V[0, 1]))))


def create_app(runs_root: Path | None = None, learned_checkpoint: Path | None = None) -> FastAPI:
    root = runs_root or Path(os.environ.get("ADAS_RUNS_DIR", "results/api_runs"))
    ckpt = learned_checkpoint or Path(os.environ.get("ADAS_LEARNED_CKPT", "results/models/r_v1/model_seed11.pt"))
    mgr = RunManager(root, ckpt)
    app = FastAPI(title="ADAS incertitude suivi — API locale de recherche", version="1.0.0")
    app.state.mgr = mgr
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:4200", "http://127.0.0.1:4200"],
                       allow_methods=["GET", "POST"], allow_headers=["*"])

    @app.exception_handler(ApiError)
    async def _api_error(_: Request, e: ApiError) -> JSONResponse:
        return JSONResponse({"detail": e.detail}, status_code=e.status)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, e: RequestValidationError) -> JSONResponse:
        return JSONResponse({"detail": json.loads(json.dumps(e.errors(), default=str))}, status_code=422)

    @app.get("/api/v1/health", response_model=Health)
    def health() -> Health:
        return Health(version=adas_uncertainty.__version__)

    @app.get("/api/v1/scenes", response_model=Page[SceneSummary])
    def scenes(origin: str | None = None, split: str | None = None, cursor: int = Query(0, ge=0),
               limit: int = Query(20, ge=1, le=100)) -> Page[SceneSummary]:
        if split == "test":
            raise ApiError(403, "split test verrouillé : commande scellée uniquement")
        ids = list_scene_ids() if origin in (None, "simulated") else []
        if split not in (None, "simulation"):
            ids = []
        page = ids[cursor:cursor + limit]
        items = []
        for sid in page:
            o = resolve_scene(sid)
            items.append(SceneSummary(scene_id=sid, origin="simulated", split="simulation",
                                      width_px=o.scene.width_px, height_px=o.scene.height_px,
                                      n_frames=len(o.scene.timestamps_s), fps=o.config.fps,
                                      license_tag="original-simulation"))
        nxt = str(cursor + limit) if cursor + limit < len(ids) else None
        return Page(items=items, next_cursor=nxt, total=len(ids))

    @app.get("/api/v1/scenes/{scene_id}/frames", response_model=Page[FrameOut])
    def frames(scene_id: str, cursor: int = Query(0, ge=0),
               limit: int = Query(100, ge=1, le=PAGE_MAX)) -> Page[FrameOut]:
        ts = resolve_scene(scene_id).scene.timestamps_s
        items = [FrameOut(frame_id=f"{scene_id}-f{i:04d}", index=i, timestamp_s=ts[i])
                 for i in range(cursor, min(cursor + limit, len(ts)))]
        return Page(items=items, next_cursor=str(cursor + limit) if cursor + limit < len(ts) else None,
                    total=len(ts))

    @app.get("/api/v1/scenes/{scene_id}/observations", response_model=Page[ObservationOut])
    def observations(scene_id: str, cursor: int = Query(0, ge=0),
                     limit: int = Query(100, ge=1, le=PAGE_MAX)) -> Page[ObservationOut]:
        o = resolve_scene(scene_id)  # scène publique seulement : GT jamais sérialisée ici
        flat = [d for fr in o.scene.detections for d in fr]
        items = [ObservationOut(detection_id=d.detection_id, frame_id=f"{scene_id}-f{d.frame_index:04d}",
                                bbox_xyxy_px=d.bbox_xyxy_px, score=d.score,
                                feature_schema=list(o.scene.feature_schema), features=list(d.features))
                 for d in flat[cursor:cursor + limit]]
        return Page(items=items, next_cursor=str(cursor + limit) if cursor + limit < len(flat) else None,
                    total=len(flat))

    @app.get("/api/v1/experiments")
    def list_experiments(cursor: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100)) -> dict[str, Any]:
        ids = sorted((d.name for d in mgr.root.iterdir() if d.is_dir() and RUN_ID_RE.match(d.name)),
                     key=lambda n: -(mgr.root / n).stat().st_mtime) if mgr.root.exists() else []
        items = []
        for rid in ids[cursor:cursor + limit]:
            try:
                items.append(mgr.get_status(rid))
            except ApiError:
                continue
        return {"items": items, "total": len(ids),
                "next_cursor": str(cursor + limit) if cursor + limit < len(ids) else None}

    @app.post("/api/v1/experiments", status_code=202)
    def create_experiment(cfg: ExperimentConfigIn) -> dict[str, Any]:
        return mgr.submit(cfg)

    @app.get("/api/v1/experiments/{run_id}")
    def get_experiment(run_id: str) -> dict[str, Any]:
        st = mgr.get_status(run_id)
        p = mgr.root / run_id / "manifest.json"
        return {**st, "manifest": json.loads(p.read_text(encoding="utf-8")) if p.exists() else None}

    @app.get("/api/v1/experiments/{run_id}/tracks", response_model=Page[TrackStateOut])
    def tracks(run_id: str, method: str | None = None, scene_id: str | None = None,
               association: str = Query("locked", pattern="^(locked|online)$"),
               cursor: int = Query(0, ge=0), limit: int = Query(200, ge=1, le=PAGE_MAX)) -> Page[TrackStateOut]:
        d = mgr.run_dir_done(run_id)
        total = 0
        items: list[TrackStateOut] = []
        with open(d / "tracks.jsonl", encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if r["association"] != association or (method and r["method"] != method)                         or (scene_id and r["scene_id"] != scene_id):
                    continue
                if cursor <= total < cursor + limit:
                    items.append(_track_dto(r))
                total += 1
        return Page(items=items, next_cursor=str(cursor + limit) if cursor + limit < total else None,
                    total=total)

    @app.get("/api/v1/experiments/{run_id}/ground-truth")
    def ground_truth(run_id: str, scene_id: str) -> dict[str, Any]:
        """Vérité terrain ARTIFICIELLE d'un run simulé (affichage et évaluation, jamais entrée tracker)."""
        d = mgr.run_dir_done(run_id)
        cfgs = json.loads((d / "config.json").read_text(encoding="utf-8"))["simulations"]
        for c in cfgs:
            sim = generate(SimConfig.model_validate(c))
            if sim.scene.scene_id == scene_id:
                return {"origin": "simulated", "label": "SIMULATION - vérité terrain artificielle",
                        "scene_id": scene_id, "unit": "px", "timestamps_s": sim.scene.timestamps_s,
                        "width_px": sim.scene.width_px, "height_px": sim.scene.height_px,
                        "centers_px": [[[s[0], s[1]] for s in ped] for ped in sim.ground_truth.states],
                        "occluded": sim.ground_truth.occluded,
                        "observations": [[{"detection_id": x.detection_id,
                                           "bbox_xyxy_px": x.bbox_xyxy_px, "score": x.score}
                                          for x in fr] for fr in sim.scene.detections]}
        raise ApiError(404, "scène inconnue pour ce run")

    @app.get("/api/v1/experiments/{run_id}/metrics")
    def metrics(run_id: str) -> dict[str, Any]:
        d = mgr.run_dir_done(run_id)
        return {"run_id": run_id, "units": {"error": "px", "velocity": "px/s"},
                "association_note": "locked = oracle de diagnostic",
                "metrics": json.loads((d / "metrics.json").read_text(encoding="utf-8"))}

    @app.get("/api/v1/experiments/{run_id}/export")
    def export(run_id: str, format: str = Query("json", pattern="^(json|csv)$")) -> Response:
        d = mgr.run_dir_done(run_id)
        buf = io.BytesIO()
        names = ["manifest.json", "config.json", "tracks.jsonl", "warnings.json", "README-results.md",
                 "metrics.csv" if format == "csv" else "metrics.json"]
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for n in names:
                z.write(d / n, n)
        return Response(buf.getvalue(), media_type="application/zip",
                        headers={"Content-Disposition": f'attachment; filename="{run_id}.zip"'})

    return app


def _track_dto(r: dict[str, Any]) -> TrackStateOut:
    x = r["x"]
    return TrackStateOut(
        scene_id=r["scene_id"], method=r["method"], mode_association=r["association"],
        track_id=r["track_id"], frame_id=f"{r['scene_id']}-f{r['frame']:04d}", frame_index=r["frame"],
        xy_px=(x[0], x[1]), velocity_px_s=(x[2], x[3]), covariance_4x4=r["P"],
        measurement_covariance_2x2=r["R"], mode=r["mode"], ellipse95=_ellipse(r["P"]),
        bbox_for_display=tuple(r["bbox_xyxy_px"]),
    )


app = create_app()
