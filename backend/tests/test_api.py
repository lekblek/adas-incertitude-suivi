import io
import time
import zipfile

import pytest
from fastapi.testclient import TestClient

from adas_uncertainty.api.main import create_app

CFG = {"methods": ["fixed", "confidence"], "seed": 7,
       "scenario": {"n_frames": 30, "n_pedestrians": 2, "dropout_rate": 0.2,
                    "occlusion_frames": [10, 5]}}


@pytest.fixture()
def client(tmp_path):
    app = create_app(tmp_path / "runs", tmp_path / "missing.pt")
    return TestClient(app)


def _wait(client, run_id: str) -> dict:
    for _ in range(200):
        r = client.get(f"/api/v1/experiments/{run_id}")
        if r.json()["status"] in ("succeeded", "failed"):
            return r.json()
        time.sleep(0.05)
    raise AssertionError("timeout")


def test_health_and_openapi(client) -> None:
    assert client.get("/api/v1/health").json() == {"status": "ok", "version": "0.1.0"}
    spec = client.get("/openapi.json").json()
    assert "/api/v1/experiments" in spec["paths"]


def test_scenes_pagination_and_test_split_locked(client) -> None:
    r = client.get("/api/v1/scenes?limit=5").json()
    assert len(r["items"]) == 5 and r["next_cursor"] == "5" and r["total"] == 45
    assert client.get("/api/v1/scenes?split=test").status_code == 403


def test_observations_have_no_gt(client) -> None:
    r = client.get("/api/v1/scenes/hetero-s11/observations?limit=3")
    assert r.status_code == 200
    body = r.text
    for forbidden in ("oracle", "ground_truth", "occluded", "sigma_px"):
        assert forbidden not in body
    assert r.json()["items"][0]["class"] == "pedestrian"


def test_post_202_run_and_idempotence_and_export(client) -> None:
    r = client.post("/api/v1/experiments", json=CFG)
    assert r.status_code == 202
    run_id = r.json()["run_id"]
    assert _wait(client, run_id)["status"] == "succeeded"
    r2 = client.post("/api/v1/experiments", json=CFG)
    assert r2.status_code == 202 and r2.json()["run_id"] == run_id and r2.json()["status"] == "succeeded"
    m = client.get(f"/api/v1/experiments/{run_id}/metrics").json()
    sc = next(iter(m["metrics"].values()))
    assert set(sc) == {"fixed", "confidence"}
    assert sc["fixed"]["all"]["n_eligible_frames"] == sc["fixed"]["all"]["n_pred_frames"] + sc["fixed"]["all"]["n_miss_frames"]
    t = client.get(f"/api/v1/experiments/{run_id}/tracks?method=fixed&limit=3").json()
    assert len(t["items"]) == 3 and t["items"][0]["ellipse95"]["semi_major_px"] > 0
    z = client.get(f"/api/v1/experiments/{run_id}/export?format=csv")
    names = zipfile.ZipFile(io.BytesIO(z.content)).namelist()
    assert "metrics.csv" in names and "manifest.json" in names


def test_422_404_409(client) -> None:
    assert client.post("/api/v1/experiments", json={"methods": ["fixed"]}).status_code == 422
    bad = {**CFG, "scenario": {"n_frames": 30, "bogus": 1}}
    assert client.post("/api/v1/experiments", json=bad).status_code == 422
    assert client.get("/api/v1/experiments/0123456789abcdef").status_code == 404
    assert client.get("/api/v1/experiments/..%2F..%2Fetc").status_code in (404, 422)
    r = client.post("/api/v1/experiments", json={**CFG, "methods": ["learned"]})
    assert r.status_code == 409


def test_409_incomplete_and_path_traversal(client) -> None:
    mgr = client.app.state.mgr
    mgr._set("aaaaaaaaaaaaaaaa", "running")
    assert client.get("/api/v1/experiments/aaaaaaaaaaaaaaaa/metrics").status_code == 409
    assert client.get("/api/v1/experiments/aaaaaaaaaaaaaaaa/tracks").status_code == 409
    assert client.get("/api/v1/scenes/..%2Fsecret-s1/frames").status_code == 404
    assert client.get("/api/v1/scenes/nope-s11/frames").status_code == 404


def test_429_when_run_active(client) -> None:
    client.app.state.mgr._active = "busy"
    assert client.post("/api/v1/experiments", json=CFG).status_code == 429


def test_list_runs_and_ground_truth_for_simulated_run(client) -> None:
    run_id = client.post("/api/v1/experiments", json=CFG).json()["run_id"]
    assert _wait(client, run_id)["status"] == "succeeded"
    lst = client.get("/api/v1/experiments").json()
    assert lst["total"] == 1 and lst["items"][0]["run_id"] == run_id
    metrics = client.get(f"/api/v1/experiments/{run_id}/metrics").json()["metrics"]
    scene_id = next(iter(metrics))
    gt = client.get(f"/api/v1/experiments/{run_id}/ground-truth?scene_id={scene_id}").json()
    assert gt["origin"] == "simulated" and gt["unit"] == "px" and len(gt["centers_px"]) == 2
    assert client.get(f"/api/v1/experiments/{run_id}/ground-truth?scene_id=zzz-s1").status_code == 404
