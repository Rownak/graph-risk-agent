"""Feature-only XGBoost baseline (first E1 row) over seeds 0-4."""

import logging
import sys

import numpy as np
from omegaconf import DictConfig, OmegaConf
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score
from xgboost import XGBClassifier

from user_graph_fraud_review_agent.config import artifact_dir, compose_config
from user_graph_fraud_review_agent.data.graph import Graph
from user_graph_fraud_review_agent.data.load import load_graph
from user_graph_fraud_review_agent.data.splits import get_splits
from user_graph_fraud_review_agent.results import write_result

logger = logging.getLogger(__name__)


def parse_seeds(text: str) -> list[int]:
    """Parse ``"0-4"`` or ``"0,2,4"`` into a list of seeds."""
    if "-" in text:
        lo, hi = text.split("-")
        return list(range(int(lo), int(hi) + 1))
    return [int(s) for s in text.split(",")]


def train_xgb(
    x: np.ndarray,
    y: np.ndarray,
    train_idx: np.ndarray,
    val_idx: np.ndarray,
    params: dict,
    seed: int,
) -> XGBClassifier:
    """Train XGBoost with early stopping on the validation split only.

    The test split is deliberately not a parameter, so it cannot reach training
    or early stopping.

    Args:
        x: Feature matrix (N, F).
        y: Labels (N,).
        train_idx: Training node indices.
        val_idx: Validation node indices (early stopping).
        params: ``XGBClassifier`` keyword arguments.
        seed: Random seed.

    Returns:
        The fitted classifier.
    """
    model = XGBClassifier(**params, random_state=seed)
    model.fit(x[train_idx], y[train_idx], eval_set=[(x[val_idx], y[val_idx])], verbose=False)
    return model


def predict_raw(model: XGBClassifier, x: np.ndarray) -> np.ndarray:
    """Return the positive-class probability for every row of ``x``."""
    return model.predict_proba(x)[:, 1]


def recall_at_precision(y: np.ndarray, score: np.ndarray, precision: float) -> float:
    """Highest recall among thresholds whose precision is at least ``precision``.

    Args:
        y: Binary labels.
        score: Scores.
        precision: Required precision, e.g. 0.9.

    Returns:
        The recall, or 0.0 if no threshold reaches the precision.
    """
    prec, rec, _ = precision_recall_curve(y, score)
    ok = prec >= precision
    return float(rec[ok].max()) if ok.any() else 0.0


def evaluate(y: np.ndarray, score: np.ndarray, precision: float) -> dict[str, float]:
    """Compute the E1 tabular metrics on one split."""
    return {
        "auc_pr": float(average_precision_score(y, score)),
        "roc_auc": float(roc_auc_score(y, score)),
        f"recall_at_p{int(precision * 100)}": recall_at_precision(y, score, precision),
    }


def run(cfg: DictConfig, graph: Graph, seeds: list[int]) -> dict[int, dict[str, float]]:
    """Train and evaluate on test for each seed, saving every model.

    Args:
        cfg: The composed config.
        graph: The loaded graph.
        seeds: Seeds to run.

    Returns:
        ``{seed: test metrics}``. Models are saved to
        ``artifacts/<dataset>/models/xgb_seed{k}.json``.
    """
    params = OmegaConf.to_container(cfg.model.params, resolve=True)
    out_dir = artifact_dir(cfg, "models")
    out_dir.mkdir(parents=True, exist_ok=True)
    metrics = {}
    for seed in seeds:
        split = get_splits(graph, seed, cfg.split)
        model = train_xgb(graph.x, graph.y, split.train, split.val, params, seed)
        model.save_model(out_dir / f"xgb_seed{seed}.json")
        # Test is touched only here, after training is finished.
        score = predict_raw(model, graph.x[split.test])
        metrics[seed] = evaluate(graph.y[split.test], score, cfg.model.precision_target)
        logger.info("seed %d: %s (best_iteration=%d)", seed, metrics[seed], model.best_iteration)
    return metrics


def main(argv: list[str] | None = None) -> None:
    """CLI: ``python -m <package>.models.xgb [--seeds 0-4] [hydra overrides]``."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    argv = list(sys.argv[1:] if argv is None else argv)
    seeds_arg = None
    if "--seeds" in argv:
        i = argv.index("--seeds")
        seeds_arg = argv[i + 1]
        del argv[i : i + 2]
    cfg = compose_config(argv)
    seeds = parse_seeds(seeds_arg) if seeds_arg else list(cfg.split.seeds)
    graph = load_graph(cfg.data)
    metrics = run(cfg, graph, seeds)
    path = write_result("e1_xgb", cfg.data.name, metrics, cfg, allow_partial=len(seeds) < 5)
    logger.info("wrote %s", path)


if __name__ == "__main__":
    main()
