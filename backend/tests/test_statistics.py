import numpy as np
import pytest

from adas_uncertainty.evaluation.statistics import Units, decide, paired_bootstrap_ci


def test_ci_constant_difference_excludes_zero() -> None:
    lo, hi = paired_bootstrap_ci(np.full(8, 1.0))
    assert lo == pytest.approx(1.0) and hi == pytest.approx(1.0)


def test_ci_symmetric_noise_includes_zero_and_is_deterministic() -> None:
    d = np.array([-1.0, 1.0, -2.0, 2.0, 0.5, -0.5])
    lo, hi = paired_bootstrap_ci(d)
    assert lo < 0 < hi
    assert (lo, hi) == paired_bootstrap_ci(d)


def test_ci_not_computable() -> None:
    with pytest.raises(ValueError):
        paired_bootstrap_ci(np.array([1.0]))
    with pytest.raises(ValueError):
        paired_bootstrap_ci(np.array([1.0, np.nan]))


def _units(err_l, gap_l, miss_l=0.0) -> Units:
    n = 6
    jitter = np.linspace(-0.1, 0.1, n)
    return Units(
        err={"fixed": 10 + jitter, "confidence": 9 + jitter, "learned": err_l + jitter},
        gap={"fixed": 8 + jitter, "confidence": 6 + jitter, "learned": gap_l + jitter},
        miss_pp={"fixed": np.zeros(n), "confidence": np.zeros(n), "learned": np.full(n, miss_l)},
    )


def test_decision_supported_when_all_conditions_met() -> None:
    r = decide(_units(err_l=7.0, gap_l=2.0), "learned")  # gain 22 %, gap -4 pp, IC > 0
    assert r["decision"] == "soutenue" and r["ci_ok"] and r["effect_ok"]


def test_decision_not_supported_when_effect_too_small() -> None:
    r = decide(_units(err_l=8.9, gap_l=5.9), "learned")  # gain ~1 %, IC pas forcément > seuil
    assert r["decision"] == "non_soutenue"


def test_decision_not_supported_when_miss_rate_worse_than_2pp() -> None:
    r = decide(_units(err_l=7.0, gap_l=2.0, miss_l=3.0), "learned")
    assert r["decision"] == "non_soutenue" and not r["miss_ok"]


def test_decision_insufficient_with_few_units() -> None:
    u = Units(err={k: np.ones(3) for k in ("fixed", "confidence", "learned")},
              gap={k: np.ones(3) for k in ("fixed", "confidence", "learned")},
              miss_pp={k: np.zeros(3) for k in ("fixed", "confidence", "learned")})
    assert decide(u, "learned")["decision"] == "insuffisante"


def test_tie_with_zero_difference_is_not_supported() -> None:
    n = 6
    z = {k: np.full(n, 5.0) for k in ("fixed", "confidence", "learned")}
    r = decide(Units(err=z, gap=z, miss_pp={k: np.zeros(n) for k in z}), "learned")
    assert r["decision"] == "non_soutenue"
