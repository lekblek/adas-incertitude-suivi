import numpy as np
import pytest

from adas_uncertainty.detector.adapter import StubDetector
from adas_uncertainty.detector.cache import CacheIntegrityError, build_cache, load_cache
from adas_uncertainty.detector.features import compute_features


def _frames(n: int = 4):
    rng = np.random.default_rng(0)
    for _ in range(n):
        yield rng.integers(0, 255, (120, 200, 3), dtype=np.uint8)


def _build(tmp_path):
    boxes = [[(10, 10, 60, 100, 0.9)], [], [(20, 20, 70, 110, 0.4), (100, 10, 150, 100, 0.2)], [(30, 30, 80, 100, 0.7)]]
    return build_cache(
        _frames(), StubDetector(boxes), "seq-test", 10.0, tmp_path,
        license_note="test", pretraining_note="test", score_threshold=0.1,
    )


def test_cache_hash_identical_on_two_loads_and_empty_frames_kept(tmp_path) -> None:
    man = _build(tmp_path)
    s1, m1 = load_cache(tmp_path)
    s2, m2 = load_cache(tmp_path)
    assert m1.detections_sha256 == m2.detections_sha256 == man.detections_sha256
    assert s1.model_dump_json() == s2.model_dump_json()
    assert [len(d) for d in s1.detections] == [1, 0, 2, 1]  # observation manquante = liste vide
    assert s1.timestamps_s == [0.0, 0.1, 0.2, 0.3]


def test_tampered_cache_is_rejected(tmp_path) -> None:
    _build(tmp_path)
    p = tmp_path / "detections.json"
    p.write_text(p.read_text().replace("0.9", "0.8"))
    with pytest.raises(CacheIntegrityError):
        load_cache(tmp_path)


def test_features_in_range_and_causal_schema() -> None:
    img = np.full((100, 100, 3), 128, dtype=np.uint8)
    f = compute_features(img, (10, 10, 50, 90), 0.5)
    assert len(f) == 7 and all(0.0 <= x <= 1.0 for x in f)
    assert f[5] == 0.0  # image uniforme : netteté nulle
    assert abs(f[6] - 128 / 255) < 1e-9


def test_invalid_inputs_raise() -> None:
    img = np.zeros((50, 50, 3), dtype=np.uint8)
    with pytest.raises(ValueError):
        compute_features(img, (60, 60, 70, 70), 0.5)  # hors image
    with pytest.raises(ValueError):
        compute_features(img, (0, 0, 20, 20), float("nan"))
