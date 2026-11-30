import json

import pytest

from user_graph_fraud_review_agent.results import write_result

CFG = {"model": "xgb", "lr": 0.1}


def _metrics(seeds):
    return {s: {"auc_pr": 0.5 + 0.01 * s, "roc_auc": 0.9} for s in seeds}


def test_writes_per_seed_summary_config_hash(tmp_path):
    p = write_result("e1_x", "amazon", _metrics(range(5)), CFG, results_dir=tmp_path)
    assert p == tmp_path / "amazon" / "e1_x.json"
    d = json.loads(p.read_text())
    assert d["seeds"] == [0, 1, 2, 3, 4] and d["config"] == CFG
    assert d["summary"]["auc_pr"]["mean"] == pytest.approx(0.52)
    assert d["summary"]["auc_pr"]["std"] == pytest.approx(0.0158114, rel=1e-4)
    assert d["git_hash"] and d["allow_partial"] is False


def test_refuses_fewer_than_five_seeds(tmp_path):
    with pytest.raises(ValueError, match="need 5"):
        write_result("e1_x", "amazon", _metrics(range(3)), CFG, results_dir=tmp_path)
    assert not (tmp_path / "amazon").exists()


def test_allow_partial_is_recorded(tmp_path):
    p = write_result("e1_x", "amazon", _metrics(range(2)), CFG, True, tmp_path)
    assert json.loads(p.read_text())["allow_partial"] is True


def test_inconsistent_metrics_rejected(tmp_path):
    m = _metrics(range(5))
    m[3] = {"auc_pr": 0.1}
    with pytest.raises(ValueError, match="different metrics"):
        write_result("e1_x", "amazon", m, CFG, results_dir=tmp_path)
