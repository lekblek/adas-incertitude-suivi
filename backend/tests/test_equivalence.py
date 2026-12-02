import numpy as np

from adas_uncertainty.evaluation.equivalence import tost


def test_tost_equivalent_when_tight_around_zero() -> None:
    rng = np.random.default_rng(0)
    d = rng.normal(0.0, 0.01, 60)
    assert tost(d, 0.1)["verdict"] == "equivalent"


def test_tost_inconclusive_small_n() -> None:
    d = np.array([-1.0, 2.0, 0.5, -0.3, 1.2])
    assert tost(d, 0.1)["verdict"] == "non_concluant"


def test_tost_different_when_shifted() -> None:
    d = np.full(10, 1.0) + np.linspace(-0.01, 0.01, 10)
    assert tost(d, 0.1)["verdict"] == "different_hors_marge"
