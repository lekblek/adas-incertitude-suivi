"""DTO de l'API v1 (docs/07). Géométrie en pixels ; P 4x4 mixte ; R 2x2 en px²."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ScenarioOverrides(BaseModel):
    """Paramètres de simulation libres (tout champ inconnu => 422)."""

    model_config = ConfigDict(extra="forbid")
    n_frames: int = Field(default=100, ge=10, le=600)
    n_pedestrians: int = Field(default=2, ge=1, le=8)
    noise_sigma_px: float = Field(default=4.0, gt=0, le=50)
    noise_kind: Literal["constant", "heteroscedastic"] = "constant"
    dropout_rate: float = Field(default=0.0, ge=0, lt=1)
    occlusion_frames: tuple[int, int] | None = Field(
        default=None, description="[début, longueur] appliqué au piéton 0")
    jump_prob: float = Field(default=0.0, ge=0, le=1)
    false_positive_rate: float = Field(default=0.0, ge=0, le=3)
    crossing: bool = False


class ExperimentConfigIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    origin: Literal["simulated"] = "simulated"
    scene_ids: list[str] | None = None
    scenario: ScenarioOverrides | None = None
    methods: list[Literal["fixed", "confidence", "learned"]] = Field(min_length=1)
    seed: int = Field(default=42, ge=0, le=2**31 - 1)
    detector_manifest_id: str | None = None
    association_mode: Literal["locked", "online"] = "locked"
    protocol_version: Literal["v1"] = "v1"

    @model_validator(mode="after")
    def _one_source(self) -> ExperimentConfigIn:
        if (self.scene_ids is None) == (self.scenario is None):
            raise ValueError("fournir exactement un de scene_ids ou scenario")
        if len(set(self.methods)) != len(self.methods):
            raise ValueError("méthodes dupliquées")
        return self


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    version: str


class SceneSummary(BaseModel):
    scene_id: str
    origin: Literal["simulated", "kitti"]
    split: str
    width_px: int
    height_px: int
    n_frames: int
    fps: float
    license_tag: str


class Page[T](BaseModel):
    items: list[T]
    next_cursor: str | None = None
    total: int


class FrameOut(BaseModel):
    frame_id: str
    index: int
    timestamp_s: float
    image_ref: str | None = None


class ObservationOut(BaseModel):
    detection_id: str
    frame_id: str
    cls: Literal["pedestrian"] = Field("pedestrian", alias="class")
    bbox_xyxy_px: tuple[float, float, float, float]
    score: float
    feature_schema: list[str]
    features: list[float]
    model_config = ConfigDict(populate_by_name=True)


class RunStatus(BaseModel):
    run_id: str
    status: Literal["queued", "running", "succeeded", "failed"]
    error: str | None = None


class Ellipse95(BaseModel):
    semi_major_px: float
    semi_minor_px: float
    angle_deg: float
    label: str = "incertitude du modèle (95 %)"


class TrackStateOut(BaseModel):
    scene_id: str
    method: str
    mode_association: str
    track_id: int
    frame_id: str
    frame_index: int
    xy_px: tuple[float, float]
    velocity_px_s: tuple[float, float]
    covariance_4x4: list[list[float]]
    measurement_covariance_2x2: list[list[float]] | None
    mode: Literal["init", "predict", "update"]
    ellipse95: Ellipse95
    bbox_for_display: tuple[float, float, float, float]


class ErrorBody(BaseModel):
    detail: str
