"""Config-driven loader for ``.mat`` fraud graphs (CARE-GNN release format)."""

import logging
from pathlib import Path

import numpy as np
import scipy.io
from omegaconf import DictConfig

from user_graph_fraud_review_agent.config import CONFIG_DIR
from user_graph_fraud_review_agent.data.graph import Graph

logger = logging.getLogger(__name__)

REPO_ROOT = CONFIG_DIR.parent


def load_graph(cfg: DictConfig) -> Graph:
    """Load a graph described by a dataset config and verify its stats.

    Args:
        cfg: The ``data`` config node (e.g. ``compose_config().data``).

    Returns:
        The loaded :class:`Graph`, with no scipy-sparse types.

    Raises:
        FileNotFoundError: If the data file does not exist.
        ValueError: If the format is unsupported, or any loaded stat differs from
            the config's ``expected`` block.
    """
    if cfg.format != "mat":
        raise ValueError(f"Unsupported data format: {cfg.format!r}")
    path = Path(cfg.path)
    if not path.is_absolute():
        path = REPO_ROOT / path
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    mat = scipy.io.loadmat(path)
    x = mat[cfg.mat_keys.features].toarray().astype(np.float32)
    y = np.asarray(mat[cfg.mat_keys.label]).ravel().astype(np.int8)
    labeled = np.ones(len(y), dtype=bool)
    if cfg.unlabeled is not None:
        labeled[: cfg.unlabeled.first_n] = False

    relations = {}
    for name, key in cfg.mat_keys.relations.items():
        coo = mat[key].tocoo()
        relations[name] = np.stack([coo.row, coo.col], axis=1).astype(np.int64)

    graph = Graph(name=cfg.name, x=x, y=y, labeled=labeled, relations=relations)
    _verify(graph, cfg.expected)
    return graph


def _verify(graph: Graph, expected: DictConfig) -> None:
    """Log graph stats and raise if any differs from the expected block."""
    n_labeled = int(graph.labeled.sum())
    fraud_rate = float(graph.y[graph.labeled].mean())
    edges = {name: len(e) for name, e in graph.relations.items()}
    logger.info(
        "%s: N=%d F=%d labeled=%d fraud_rate=%.4f edges=%s",
        graph.name,
        graph.num_nodes,
        graph.x.shape[1],
        n_labeled,
        fraud_rate,
        edges,
    )

    problems = []
    if graph.num_nodes != expected.num_nodes:
        problems.append(f"num_nodes {graph.num_nodes} != {expected.num_nodes}")
    if graph.x.shape[1] != expected.num_features:
        problems.append(f"num_features {graph.x.shape[1]} != {expected.num_features}")
    if n_labeled != expected.num_labeled:
        problems.append(f"num_labeled {n_labeled} != {expected.num_labeled}")
    if abs(fraud_rate - expected.fraud_rate) > expected.fraud_rate_tol:
        problems.append(f"fraud_rate {fraud_rate:.4f} != {expected.fraud_rate} (tol)")
    for name, count in expected.edges.items():
        if edges.get(name) != count:
            problems.append(f"edges[{name}] {edges.get(name)} != {count}")
    if set(edges) != set(expected.edges):
        problems.append(f"relations {sorted(edges)} != {sorted(expected.edges)}")
    if problems:
        raise ValueError(f"{graph.name} stats differ from config: " + "; ".join(problems))
