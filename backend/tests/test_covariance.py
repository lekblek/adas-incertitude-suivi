import numpy as np
import pytest
import torch

from adas_uncertainty.learning.dataset import from_simulation
from adas_uncertainty.learning.features import FeatureError, feature_matrix
from adas_uncertainty.learning.infer import LearnedR
from adas_uncertainty.learning.network import CovarianceNet, gaussian_nll, residual_bounds
from adas_uncertainty.learning.train import TrainConfig, train_model
from adas_uncertainty.sim.generator import generate
from adas_uncertainty.sim.models import Detection, NoiseConfig, SimConfig
from adas_uncertainty.tracking.engine import TrackerParams, run_tracker
from adas_uncertainty.tracking.kalman import KalmanCV, KalmanParams


def test_R_is_spd_bounded_even_for_extreme_inputs() -> None:
    net = CovarianceNet(3, np.array([0.5, 0.5]), np.array([100.0, 100.0]))
    for scale in (0.0, 1e3, -1e3):
        r = net(torch.full((4, 3), scale))
        assert torch.all(r >= 0.5 - 1e-6) and torch.all(r <= 100.0 + 1e-6)
        R = np.diag(r[0].detach().numpy().astype(float))
        assert np.linalg.eigvalsh(R).min() > 0
        KalmanCV(np.zeros(2), KalmanParams()).update(np.array([1.0, 1.0]), R)  # S résoluble


def test_gradients_finite_and_invalid_bounds_rejected() -> None:
    net = CovarianceNet(2, np.array([1.0, 1.0]), np.array([50.0, 50.0]))
    loss = gaussian_nll(net(torch.randn(8, 2)), torch.randn(8, 2)).mean()
    loss.backward()
    assert all(torch.all(torch.isfinite(p.grad)) for p in net.parameters())
    with pytest.raises(ValueError):
        CovarianceNet(2, np.array([1.0, 5.0]), np.array([0.5, 6.0]))


def test_feature_rejection() -> None:
    d = Detection(detection_id="a", frame_index=0, bbox_xyxy_px=(0, 0, 1, 1), score=0.5,
                  features=(0.5, 0.1, 0.1, 0.5, 0.5, float("nan"), 0.5))
    with pytest.raises(FeatureError):
        feature_matrix([d])
    d2 = d.model_copy(update={"features": (0.5, 0.1, 0.1, 9.0, 0.5, 0.5, 0.5)})
    with pytest.raises(FeatureError):
        feature_matrix([d2])


def test_training_learns_heteroscedasticity_and_provider_not_called_without_detection(tmp_path) -> None:
    cfg = SimConfig(name="h", n_frames=200, n_pedestrians=4,
                    noise=NoiseConfig(kind="heteroscedastic", sigma_px=2.0, gain=4.0))
    names = TrainConfig().features
    tr = [from_simulation(generate(cfg.model_copy(update={"seed": s})), names) for s in (1, 2, 3)]
    va = [from_simulation(generate(cfg.model_copy(update={"seed": 9})), names)]
    info = train_model(tr, va, TrainConfig(max_epochs=150, seed=11), tmp_path)
    assert np.isfinite(info["best_val_nll"])
    prov = LearnedR.load(tmp_path / "model_seed11.pt")
    out = generate(cfg.model_copy(update={"seed": 123}))
    dets = [d for f in out.scene.detections for d in f]
    r_pred = np.array([prov(d)[0, 0] for d in dets])
    q = np.array([d.features[5] for d in dets])  # netteté, corrélée à la qualité latente
    assert np.corrcoef(q, r_pred)[0, 1] < -0.3  # moins net -> variance plus grande
    # mesure absente : aucun appel au réseau
    calls = prov.calls
    run_tracker(out.scene.model_copy(update={"detections": [[] for _ in out.scene.detections]}),
                prov, TrackerParams(), "online")
    assert prov.calls == calls


def test_bounds_from_residuals_positive() -> None:
    lo, hi = residual_bounds(np.random.default_rng(0).normal(0, 3, (500, 2)))
    assert np.all(lo > 0) and np.all(hi > lo)
