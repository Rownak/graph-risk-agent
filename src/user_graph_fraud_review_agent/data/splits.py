"""Deterministic stratified train/val/test splits, saved and reloaded from disk."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from omegaconf import DictConfig

from user_graph_fraud_review_agent.data.graph import Graph


@dataclass(frozen=True)
class Split:
    """Disjoint node-index sets for one seed.

    Attributes:
        train: Sorted int64 train indices.
        val: Sorted int64 validation indices.
        test: Sorted int64 test indices.
    """

    train: np.ndarray
    val: np.ndarray
    test: np.ndarray


def make_splits(graph: Graph, seed: int, ratios: tuple[float, float, float]) -> Split:
    """Build a stratified split over the labeled nodes only.

    Each class is shuffled with ``default_rng(seed)`` and cut by ratio, so class
    proportions match across train, val and test. Unlabeled nodes are in no set.

    Args:
        graph: The graph (uses ``y`` and ``labeled``).
        seed: Random seed.
        ratios: ``(train, val, test)`` fractions summing to 1.

    Returns:
        The :class:`Split`.
    """
    rng = np.random.default_rng(seed)
    parts: list[list[np.ndarray]] = [[], [], []]
    for cls in (0, 1):
        idx = np.flatnonzero(graph.labeled & (graph.y == cls))
        idx = rng.permutation(idx)
        n_train = round(ratios[0] * len(idx))
        n_val = round(ratios[1] * len(idx))
        parts[0].append(idx[:n_train])
        parts[1].append(idx[n_train : n_train + n_val])
        parts[2].append(idx[n_train + n_val :])
    train, val, test = (np.sort(np.concatenate(p)).astype(np.int64) for p in parts)
    return Split(train=train, val=val, test=test)


def get_splits(graph: Graph, seed: int, cfg: DictConfig, root: Path | None = None) -> Split:
    """Load the saved split for a seed, creating and saving it if absent.

    Args:
        graph: The graph.
        seed: Random seed.
        cfg: The ``split`` config node (``ratios``, ``dir``).
        root: Base directory for ``cfg.dir``. Defaults to the current directory.

    Returns:
        The :class:`Split`. A saved file is never regenerated.

    Raises:
        ValueError: If a saved split does not match the graph's labeled nodes.
    """
    path = Path(root or ".") / cfg.dir / graph.name / "splits" / f"seed_{seed}.npz"
    if path.exists():
        with np.load(path) as f:
            split = Split(train=f["train"], val=f["val"], test=f["test"])
        n_saved = len(split.train) + len(split.val) + len(split.test)
        if n_saved != int(graph.labeled.sum()):
            raise ValueError(f"{path} does not match the graph; delete it to regenerate")
        return split
    ratios = (cfg.ratios.train, cfg.ratios.val, cfg.ratios.test)
    split = make_splits(graph, seed, ratios)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, train=split.train, val=split.val, test=split.test)
    return split
