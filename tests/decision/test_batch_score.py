import csv

import numpy as np

from user_graph_fraud_review_agent.config import compose_config
from user_graph_fraud_review_agent.data.splits import make_splits
from user_graph_fraud_review_agent.decision.bands import assign_band
from user_graph_fraud_review_agent.decision.batch_score import COLUMNS, build_rows, write_scores
from user_graph_fraud_review_agent.decision.calibrate import fit_calibrator


def test_assign_band_boundaries():
    cfg = compose_config().decision
    assert assign_band(0.2999, cfg) == "clear"
    assert assign_band(0.3, cfg) == "review"
    assert assign_band(0.7999, cfg) == "review"
    assert assign_band(0.8, cfg) == "block"


def test_scores_table_schema_and_row_count(synthetic_graph, tmp_path):
    g = synthetic_graph
    cfg = compose_config()
    split = make_splits(g, 0, (0.4, 0.2, 0.4))
    raw = np.random.default_rng(0).random(g.num_nodes)
    cal = fit_calibrator(raw[split.val], g.y[split.val])
    rows = build_rows(g, split, raw, cal, cfg.decision, "xgb_seed0")
    path = tmp_path / "scores.csv"
    write_scores(rows, path)

    with open(path) as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == COLUMNS
        out = list(reader)
    assert len(out) == int(g.labeled.sum())  # unlabeled nodes get no row
    ids = [int(r["user_id"]) for r in out]
    assert len(set(ids)) == len(ids) and g.labeled[ids].all()
    assert {r["band"] for r in out} <= {"clear", "review", "block"}
    assert {r["split"] for r in out} <= {"train", "val", "test"}
    assert {r["model_id"] for r in out} == {"xgb_seed0"}
