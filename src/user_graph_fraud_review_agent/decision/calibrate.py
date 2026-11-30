"""Isotonic calibration fit on validation scores, with ECE and Brier."""

import logging
import pickle
import sys

import numpy as np
from omegaconf import DictConfig
from sklearn.isotonic import IsotonicRegression
from xgboost import XGBClassifier

from user_graph_fraud_review_agent.config import artifact_dir, compose_config
from user_graph_fraud_review_agent.data.graph import Graph
from user_graph_fraud_review_agent.data.load import load_graph
from user_graph_fraud_review_agent.data.splits import Split, get_splits
from user_graph_fraud_review_agent.models.xgb import predict_raw
from user_graph_fraud_review_agent.results import write_result

logger = logging.getLogger(__name__)


def fit_calibrator(score_val: np.ndarray, y_val: np.ndarray) -> IsotonicRegression:
    """Fit isotonic regression on validation scores only.

    Args:
        score_val: Raw scores of validation nodes.
        y_val: Their labels.

    Returns:
        The fitted calibrator (out-of-range scores are clipped).
    """
    return IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0).fit(score_val, y_val)


def ece(prob: np.ndarray, y: np.ndarray, n_bins: int = 15) -> float:
    """Expected calibration error with equal-width bins.

    Args:
        prob: Predicted probabilities.
        y: Binary labels.
        n_bins: Number of equal-width bins on [0, 1].

    Returns:
        Sum over bins of (bin share) x |mean label - mean probability|.
    """
    bins = np.minimum((prob * n_bins).astype(int), n_bins - 1)
    total = 0.0
    for b in range(n_bins):
        mask = bins == b
        if mask.any():
            total += mask.mean() * abs(y[mask].mean() - prob[mask].mean())
    return float(total)


def brier(prob: np.ndarray, y: np.ndarray) -> float:
    """Brier score: mean squared error between probability and label."""
    return float(np.mean((prob - y) ** 2))


def calibrate_seed(
    raw: np.ndarray, y: np.ndarray, split: Split, n_bins: int
) -> tuple[IsotonicRegression, dict[str, float]]:
    """Fit on val, report before/after metrics on test.

    Args:
        raw: Raw scores for all nodes (N,).
        y: Labels (N,).
        split: The split for this seed.
        n_bins: ECE bins.

    Returns:
        The calibrator and ``{ece_before, ece_after, brier_before, brier_after}`` on test.
    """
    cal = fit_calibrator(raw[split.val], y[split.val])
    before, after = raw[split.test], cal.predict(raw[split.test])
    y_test = y[split.test]
    return cal, {
        "ece_before": ece(before, y_test, n_bins),
        "ece_after": ece(after, y_test, n_bins),
        "brier_before": brier(before, y_test),
        "brier_after": brier(after, y_test),
    }


def load_xgb(path) -> XGBClassifier:
    """Load a saved XGBoost model, with a hint if it is missing."""
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found; run user_graph_fraud_review_agent.models.xgb first"
        )
    model = XGBClassifier()
    model.load_model(path)
    return model


def run(cfg: DictConfig, graph: Graph, seeds: list[int]) -> dict[int, dict[str, float]]:
    """Calibrate each seed's saved XGBoost model; save the serving calibrator.

    Args:
        cfg: The composed config.
        graph: The loaded graph.
        seeds: Seeds to run.

    Returns:
        ``{seed: metrics}``. The serving seed's calibrator is pickled to
        ``artifacts/<dataset>/models/xgb_seed{k}_iso.pkl``.
    """
    metrics = {}
    for seed in seeds:
        model = load_xgb(artifact_dir(cfg, "models", f"xgb_seed{seed}.json"))
        split = get_splits(graph, seed, cfg.split)
        raw = predict_raw(model, graph.x)
        cal, metrics[seed] = calibrate_seed(raw, graph.y, split, cfg.decision.n_bins)
        logger.info("seed %d: %s", seed, metrics[seed])
        if seed == cfg.decision.serving_seed:
            with open(artifact_dir(cfg, "models", f"xgb_seed{seed}_iso.pkl"), "wb") as f:
                pickle.dump(cal, f)
    return metrics


def main(argv: list[str] | None = None) -> None:
    """CLI: ``python -m user_graph_fraud_review_agent.decision.calibrate [hydra overrides]``."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    cfg = compose_config(list(sys.argv[1:] if argv is None else argv))
    graph = load_graph(cfg.data)
    metrics = run(cfg, graph, list(cfg.split.seeds))
    logger.info("wrote %s", write_result("calib_xgb", cfg.data.name, metrics, cfg))


if __name__ == "__main__":
    main()
