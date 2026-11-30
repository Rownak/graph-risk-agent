import numpy as np
import pytest

from user_graph_fraud_review_agent.data.graph import Graph


@pytest.fixture
def synthetic_graph():
    """1,000 nodes, first 100 unlabeled, ~10% fraud, non-Amazon relation names."""
    rng = np.random.default_rng(123)
    n = 1000
    y = (rng.random(n) < 0.1).astype(np.int8)
    labeled = np.ones(n, dtype=bool)
    labeled[:100] = False
    y[:100] = 0
    return Graph(
        name="synthetic",
        x=rng.random((n, 7), dtype=np.float32),
        y=y,
        labeled=labeled,
        relations={"abc": np.zeros((0, 2), dtype=np.int64)},
    )
