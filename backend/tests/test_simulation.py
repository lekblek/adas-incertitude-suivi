import numpy as np

from adas_uncertainty.sim.generator import generate, load_scene, observations_hash, write_scene
from adas_uncertainty.sim.models import NoiseConfig, OcclusionBlock, SimConfig
from adas_uncertainty.sim.scenarios import presets


def test_same_seed_same_bytes_and_other_seed_differs() -> None:
    cfg = presets()["smoke"]
    a, b = generate(cfg), generate(cfg)
    assert observations_hash(a.scene) == observations_hash(b.scene)
    c = generate(cfg.model_copy(update={"seed": cfg.seed + 1}))
    assert observations_hash(a.scene) != observations_hash(c.scene)


def test_occlusion_masks_exactly_targeted_frames() -> None:
    cfg = SimConfig(
        name="t", n_frames=40, n_pedestrians=2, noise=NoiseConfig(sigma_px=1.0),
        occlusions=[OcclusionBlock(track=0, start=10, length=7)],
    )
    out = generate(cfg)
    for t in range(40):
        pids = set(out.ground_truth.oracle_assoc[t].values())
        assert (0 in pids) == (not 10 <= t < 17)
        assert 1 in pids  # piéton 1 jamais masqué (pas de dropout)
    assert sum(out.ground_truth.occluded[0]) == 7


def test_dropout_rate_is_approximate_and_deterministic() -> None:
    cfg = SimConfig(name="d", n_frames=400, n_pedestrians=3, dropout_rate=0.3)
    out = generate(cfg)
    n = sum(len(d) for d in out.scene.detections)
    assert 0.6 < n / (400 * 3) < 0.8


def test_no_gt_leak_in_public_scene() -> None:
    out = generate(presets()["smoke"])
    text = out.scene.model_dump_json()
    for forbidden in ("states", "occluded", "oracle_assoc", "sigma_px", "quality"):
        assert forbidden not in text


def test_toy_noise_free_detection_matches_gt() -> None:
    cfg = SimConfig(name="toy", n_frames=5, n_pedestrians=1, noise=NoiseConfig(sigma_px=1e-9),
                    accel_sigma_px_s2=0.0)
    out = generate(cfg)
    st = out.states_array()
    for t, dets in enumerate(out.scene.detections):
        x1, y1, x2, y2 = dets[0].bbox_xyxy_px
        assert abs((x1 + x2) / 2 - st[0, t, 0]) < 1e-4
        assert abs((y1 + y2) / 2 - st[0, t, 1]) < 1e-4
    # vitesse constante : u_{t+1} - u_t = du * dt (hors rebond)
    assert np.allclose(np.diff(st[0, :, 0]), st[0, 1:, 2] * 0.1, atol=1e-9)


def test_write_load_roundtrip(tmp_path) -> None:
    out = generate(presets()["smoke"])
    h1 = write_scene(out, tmp_path / "a")
    h2 = write_scene(load_scene(tmp_path / "a"), tmp_path / "b")
    assert h1 == h2


def test_false_positives_flagged_in_oracle() -> None:
    out = generate(presets()["crossing_fp"])
    fps = [v for d in out.ground_truth.oracle_assoc for v in d.values() if v == -1]
    assert len(fps) > 0
