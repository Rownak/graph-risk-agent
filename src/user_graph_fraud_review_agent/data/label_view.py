"""The label view that agent tools may see (train labels only)."""

import numpy as np

from user_graph_fraud_review_agent.data.graph import Graph
from user_graph_fraud_review_agent.data.splits import Split


def train_label_view(graph: Graph, split: Split) -> np.ndarray:
    """Return labels with everything except train nodes masked as unknown.

    This is the leakage guard for evidence tools: neighbor labels from val, test
    or unlabeled nodes must never be visible.

    Args:
        graph: The graph.
        split: The split for the seed in use.

    Returns:
        Int8 array of shape (N,): 1 or 0 for train nodes, -1 elsewhere.
    """
    view = np.full(graph.num_nodes, -1, dtype=np.int8)
    view[split.train] = graph.y[split.train]
    return view
