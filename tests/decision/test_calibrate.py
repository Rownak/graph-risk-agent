import numpy as np
import pytest

from user_graph_fraud_review_agent.data.splits import Split
from user_graph_fraud_review_agent.decision.calibrate import (
    brier,
    calibrate_seed,
    ece,
    fit_calibrator,
)


def test_ece_perfect_and_worst():
    y = np.array([0, 0, 1, 1])
    assert ece(np.array([0.0, 0.0, 1.0, 1.0]), y) == 0.0
    assert ece(np.array([1.0, 1.0, 0.0, 0.0]), y) == pytest.approx(1.0)


def test_brier():
    assert brier(np.array([1.0, 0.0]), np.array([1, 0])) == 0.0
    assert brier(np.array([0.5, 0.5]), np.array([1, 0])) == 0.25


def _miscalibrated(n=6000, seed=0):
    rng = np.random.default_rng(seed)
    p = rng.random(n)
    y = (rng.random(n) < p).astype(np.int8)  # true probability is p
    return p**3, y  # monotone but badly miscalibrated scores


def test_calibration_reduces_ece_and_brier():
    raw, y = _miscalibrated()
    idx = np.arange(len(y))
    split = Split(train=idx[:1000], val=idx[1000:3000], test=idx[3000:])
    cal, m = calibrate_seed(raw, y, split, 15)
    assert m["ece_after"] < m["ece_before"] and m["brier_after"] < m["brier_before"]


def test_calibrator_fit_on_val_only():
    raw, y = _miscalibrated()
    idx = np.arange(len(y))
    split = Split(train=idx[:1000], val=idx[1000:3000], test=idx[3000:])
    cal, _ = calibrate_seed(raw, y, split, 15)
    # Every threshold the isotonic fit learned must be a validation score.
    assert set(cal.X_thresholds_) <= set(raw[split.val])
    assert 0.0 <= cal.predict(raw[split.test]).min() and cal.predict(raw[split.test]).max() <= 1.0


def test_fit_calibrator_clips_out_of_range():
    cal = fit_calibrator(np.array([0.2, 0.4, 0.6]), np.array([0, 0, 1]))
    assert np.isfinite(cal.predict(np.array([-1.0, 5.0]))).all()
