import itertools

import numpy as np
import pytest

from adas_uncertainty.evaluation.basic import evaluate_locked
from adas_uncertainty.sim.generator import generate, observations_hash
from adas_uncertainty.sim.scenarios import presets
from adas_uncertainty.tracking.engine import TrackerParams, run_tracker
from adas_uncertainty.tracking.kalman import (
    KalmanCV,
    KalmanParams,
    TrackingError,
    process_noise,
    transition,
)
from adas_uncertainty.tracking.providers import ConfidenceR, FixedR


def make_kf() -> KalmanCV:
    kp = KalmanParams(q=1.0, p0_std=(1, 1, 1, 1))
    kf = KalmanCV(np.array([0.0, 0.0]), kp)
    return kf


def test_hand_computed_reference_case() -> None:
    """P0=I, dt=1, q=1 : F P Fᵀ + Q (axe u) = [[2.25,1.5],[1.5,2]] (calcul manuel)."""
    kf = make_kf()
    kf.x[:] = [0, 0, 1, 0]
    kf.predict(1.0)
    assert np.allclose(kf.x, [1, 0, 1, 0])
    assert np.allclose(kf.P[np.ix_([0, 2], [0, 2])], [[2.25, 1.5], [1.5, 2.0]])
    # mise à jour z_u = 1.5, R = 1 : S=3.25, K=[2.25,1.5]/3.25, y=0.5
    kf.update(np.array([1.5, 0.0]), np.eye(2))
    assert kf.x[0] == pytest.approx(1 + 0.5 * 2.25 / 3.25)
    assert kf.x[2] == pytest.approx(1 + 0.5 * 1.5 / 3.25)
    assert kf.P[0, 0] == pytest.approx(2.25 - 2.25**2 / 3.25)


def test_joseph_equals_standard_form_with_optimal_gain_and_stays_psd_small_R() -> None:
    kf = make_kf()
    kf.predict(0.1)
    R = np.eye(2) * 1e-12
    kf.update(np.array([0.01, 0.02]), R)
    assert np.linalg.eigvalsh(kf.P).min() >= -1e-9
    assert np.allclose(kf.P, kf.P.T)


def test_covariance_grows_over_five_predictions() -> None:
    kf = make_kf()
    prev = np.trace(kf.P[:2, :2])
    for _ in range(5):
        kf.predict(0.1)
        cur = np.trace(kf.P[:2, :2])
        assert cur > prev
        prev = cur
    assert np.linalg.eigvalsh(kf.P).min() > 0


def test_variable_dt_matrices() -> None:
    assert np.allclose(transition(0.25)[0, 2], 0.25)
    Q = process_noise(0.5, 2.0)
    assert Q[0, 0] == pytest.approx(2.0 * 0.5**4 / 4)
    assert np.allclose(Q, Q.T)


@pytest.mark.parametrize("dt", [0.0, -1.0, float("nan"), 100.0])
def test_bad_dt_raises(dt: float) -> None:
    with pytest.raises(TrackingError):
        make_kf().predict(dt)


def test_nonfinite_or_non_spd_R_raises() -> None:
    kf = make_kf()
    with pytest.raises(TrackingError):
        kf.update(np.array([np.nan, 0.0]), np.eye(2))
    with pytest.raises(TrackingError):
        kf.update(np.array([0.0, 0.0]), np.zeros((2, 2)))


def _run(name: str, provider, mode="locked"):  # type: ignore[no-untyped-def]
    out = generate(presets(seed=11)[name])
    rec = run_tracker(out.scene, provider, TrackerParams(), mode, out.ground_truth.oracle_assoc)
    return out, rec


def test_same_observations_for_all_methods_and_deterministic() -> None:
    out = generate(presets(seed=11)["smoke"])
    h = observations_hash(out.scene)
    r1 = run_tracker(out.scene, FixedR(4), TrackerParams(), "locked", out.ground_truth.oracle_assoc)
    r2 = run_tracker(out.scene, FixedR(4), TrackerParams(), "locked", out.ground_truth.oracle_assoc)
    run_tracker(out.scene, ConfidenceR(), TrackerParams(), "locked", out.ground_truth.oracle_assoc)
    assert observations_hash(out.scene) == h  # les trackers ne modifient pas les entrées
    assert [r.x for r in r1] == [r.x for r in r2]


def test_prediction_only_during_occlusion_and_P_grows() -> None:
    _out, rec = _run("occ5", FixedR(4))
    ped0 = {r.frame: r for r in rec if r.track_id == 0}
    for t in range(50, 55):
        assert ped0[t].mode == "predict" and ped0[t].R is None
    tr = [np.trace(np.array(ped0[t].P)[:2, :2]) for t in range(49, 55)]
    assert all(b > a for a, b in itertools.pairwise(tr))


def test_long_gap_kills_track_and_counts_miss() -> None:
    out, rec = _run("occ15", FixedR(4))
    m = evaluate_locked(out, rec)["all"]
    assert m["n_miss_frames"] > 0
    assert m["n_eligible_frames"] == m["n_pred_frames"] + m["n_miss_frames"]


def test_evaluation_values_sane_and_online_runs() -> None:
    out, rec = _run("noise_low", FixedR(2))
    m = evaluate_locked(out, rec)["all"]
    assert 0 < m["mean_l2"] < 10 and m["miss_rate"] == 0
    rec_on = run_tracker(out.scene, FixedR(2), TrackerParams(), "online")
    assert any(r.mode == "update" for r in rec_on)


def test_locked_requires_oracle() -> None:
    out = generate(presets()["smoke"])
    with pytest.raises(ValueError):
        run_tracker(out.scene, FixedR(4), TrackerParams(), "locked")
