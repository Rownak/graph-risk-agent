"""Score every labeled node and write the scores table read by tools and, later, DynamoDB."""

import csv
import logging
import pickle
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from omegaconf import DictConfig

from user_graph_fraud_review_agent.config import artifact_dir, compose_config
from user_graph_fraud_review_agent.data.graph import Graph
from user_graph_fraud_review_agent.data.load import load_graph
from user_graph_fraud_review_agent.data.splits import Split, get_splits
from user_graph_fraud_review_agent.decision.bands import assign_band
from user_graph_fraud_review_agent.decision.calibrate import load_xgb
from user_graph_fraud_review_agent.models.xgb import predict_raw

logger = logging.getLogger(__name__)

COLUMNS = ["user_id", "score_raw", "score_cal", "band", "split", "model_id"]


def build_rows(
    graph: Graph,
    split: Split,
    raw: np.ndarray,
    calibrator,
    decision_cfg: DictConfig,
    model_id: str,
) -> list[dict]:
    """Build one table row per labeled node.

    Args:
        graph: The graph (``labeled`` selects the rows).
        split: Split for the serving seed.
        raw: Raw scores for all nodes (N,).
        calibrator: Fitted calibrator with ``predict``.
        decision_cfg: Decision config (band thresholds).
        model_id: Identifier stored in each row, e.g. ``xgb_seed0``.

    Returns:
        Rows with the keys in :data:`COLUMNS`, ordered by ``user_id``.
    """
    split_name = np.full(graph.num_nodes, "", dtype=object)
    for name in ("train", "val", "test"):
        split_name[getattr(split, name)] = name
    ids = np.flatnonzero(graph.labeled)
    cal = calibrator.predict(raw[ids])
    return [
        {
            "user_id": int(i),
            "score_raw": float(raw[i]),
            "score_cal": float(c),
            "band": assign_band(float(c), decision_cfg),
            "split": split_name[i],
            "model_id": model_id,
        }
        for i, c in zip(ids, cal, strict=True)
    ]


def write_scores(rows: list[dict], path: Path) -> None:
    """Write the rows to a CSV with the :data:`COLUMNS` header."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> None:
    """CLI: ``python -m user_graph_fraud_review_agent.decision.batch_score [hydra overrides]``."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    cfg = compose_config(list(sys.argv[1:] if argv is None else argv))
    seed = cfg.decision.serving_seed
    graph = load_graph(cfg.data)
    split = get_splits(graph, seed, cfg.split)
    model = load_xgb(artifact_dir(cfg, "models", f"xgb_seed{seed}.json"))
    with open(artifact_dir(cfg, "models", f"xgb_seed{seed}_iso.pkl"), "rb") as f:
        calibrator = pickle.load(f)  # noqa: S301 - our own artifact
    rows = build_rows(
        graph, split, predict_raw(model, graph.x), calibrator, cfg.decision, f"xgb_seed{seed}"
    )
    path = artifact_dir(cfg, "scores.csv")
    write_scores(rows, path)
    logger.info(
        "wrote %d rows to %s; bands: %s", len(rows), path, dict(Counter(r["band"] for r in rows))
    )


if __name__ == "__main__":
    main()
