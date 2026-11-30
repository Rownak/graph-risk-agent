import inspect

import numpy as np
import pytest
from omegaconf import OmegaConf
from xgboost import XGBClassifier

from user_graph_fraud_review_agent.config import compose_config
from user_graph_fraud_review_agent.data.splits import make_splits
from user_graph_fraud_review_agent.models import xgb as xgb_mod
from user_graph_fraud_review_agent.models.xgb import (
    evaluate,
    parse_seeds,
    recall_at_precision,
    train_xgb,
)

PARAMS = {"n_estimators": 20, "max_depth": 3, "eval_metric": "aucpr", "early_stopping_rounds": 5}


def test_parse_seeds():
    assert parse_seeds("0-4") == [0, 1, 2, 3, 4]
    assert parse_seeds("1,3") == [1, 3]


def test_training_never_receives_test_indices(synthetic_graph, monkeypatch):
    g = synthetic_graph
    s = make_splits(g, 0, (0.4, 0.2, 0.4))
    assert "test" not in str(inspect.signature(train_xgb))

    seen = {}
    real_fit = XGBClassifier.fit

    def spy(self, X, y, **kw):
        seen["train_rows"], seen["eval_rows"] = len(X), kw["eval_set"][0][0]
        return real_fit(self, X, y, **kw)

    monkeypatch.setattr(XGBClassifier, "fit", spy)
    train_xgb(g.x, g.y, s.train, s.val, PARAMS, 0)
    assert seen["train_rows"] == len(s.train)
    assert np.array_equal(seen["eval_rows"], g.x[s.val])  # early stopping sees val only


def test_recall_at_precision():
    y = np.array([1, 1, 0, 0, 1, 0])
    score = np.array([0.9, 0.8, 0.7, 0.6, 0.5, 0.1])
    assert recall_at_precision(y, score, 0.9) == pytest.approx(2 / 3)
    assert recall_at_precision(np.array([0, 1]), np.array([0.9, 0.1]), 0.9) == 0.0


def test_evaluate_keys_and_perfect_scores():
    y = np.array([0, 0, 1, 1])
    m = evaluate(y, np.array([0.1, 0.2, 0.8, 0.9]), 0.9)
    assert m == {"auc_pr": 1.0, "roc_auc": 1.0, "recall_at_p90": 1.0}


def test_run_saves_models_and_returns_metrics(synthetic_graph, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cfg = compose_config()
    cfg = OmegaConf.merge(cfg, {"model": {"params": PARAMS}})
    cfg.data.name = "synthetic"
    metrics = xgb_mod.run(cfg, synthetic_graph, [0, 1])
    assert set(metrics) == {0, 1}
    assert (tmp_path / "artifacts/synthetic/models/xgb_seed0.json").exists()
