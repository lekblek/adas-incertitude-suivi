import pytest

from adas_uncertainty.evaluation.basic import evaluate_locked
from adas_uncertainty.evaluation.tracking import online_metrics
from adas_uncertainty.sim.generator import generate
from adas_uncertainty.sim.models import NoiseConfig, SimConfig
from adas_uncertainty.tracking.engine import TrackRecord


def _toy():
    cfg = SimConfig(name="m", n_frames=10, n_pedestrians=1, noise=NoiseConfig(sigma_px=1.0),
                    accel_sigma_px_s2=0.0)
    return generate(cfg)


def _rec(out, tid_for_frame, skip=()):
    st = out.states_array()
    P = [[100.0, 0, 0, 0], [0, 100.0, 0, 0], [0, 0, 100.0, 0], [0, 0, 0, 100.0]]
    return [TrackRecord(tid_for_frame(t), t, [st[0, t, 0], st[0, t, 1], 0.0, 0.0], P, None, "predict",
                        None, (0, 0, 1, 1)) for t in range(10) if t not in skip]


def test_perfect_single_track_gives_idf1_one_and_no_switch() -> None:
    out = _toy()
    m = online_metrics(out, _rec(out, lambda t: 7))
    assert m["idf1"] == pytest.approx(1.0) and m["id_switches"] == 0 and m["fragmentations"] == 0


def test_id_change_counts_one_switch_and_lowers_idf1() -> None:
    out = _toy()
    m = online_metrics(out, _rec(out, lambda t: 1 if t < 5 else 2))
    assert m["id_switches"] == 1
    assert m["idf1"] == pytest.approx(0.5)  # 5 frames sur 10 pour la meilleure paire


def test_missing_frames_counted_as_fragmentation_and_miss_with_penalty() -> None:
    out = _toy()
    recs = _rec(out, lambda t: 0, skip=(4, 5))
    assert online_metrics(out, recs)["fragmentations"] == 1
    m = evaluate_locked(out, recs)["all"]
    assert m["n_miss_frames"] == 2 and m["n_eligible_frames"] == 10
    assert m["mean_l2_penalized"] > m["mean_l2"]  # pénalité = diagonale de l'image
    # couverture : erreur ~0 et P grande -> toutes frames prédites couvertes
    assert m["cov95"] == 1.0


def test_invalid_covariance_is_a_hard_failure() -> None:
    out = _toy()
    recs = _rec(out, lambda t: 0)
    recs[3].P = [[0.0] * 4 for _ in range(4)]
    with pytest.raises(Exception):  # noqa: B017 - singulière : erreur explicite, pas d'exclusion
        evaluate_locked(out, recs)
