import numpy as np
import pytest
from omegaconf import OmegaConf

from user_graph_fraud_review_agent.config import compose_config
from user_graph_fraud_review_agent.data.load import REPO_ROOT, load_graph

PAPER_TABLE2 = {  # undirected edge counts, CARE-GNN paper Table 2
    "amazon": {"upu": 175608, "usu": 3566479, "uvu": 1036737},
    "yelpchi": {"rur": 49315, "rtr": 573616, "rsr": 3402743},
}


def _cfg(dataset):
    return compose_config([f"dataset={dataset}"]).data


def _require(cfg):
    if not (REPO_ROOT / cfg.path).exists():
        pytest.skip(f"{cfg.path} not present")


@pytest.mark.parametrize("dataset", ["amazon", "yelpchi"])
def test_real_dataset_stats(dataset):
    cfg = _cfg(dataset)
    _require(cfg)
    g = load_graph(cfg)  # raises if any stat differs from `expected`
    assert g.x.dtype == np.float32 and g.y.dtype == np.int8
    assert all(isinstance(e, np.ndarray) and e.shape[1] == 2 for e in g.relations.values())
    # Files store both directions: exactly twice the paper's undirected counts.
    for name, count in PAPER_TABLE2[dataset].items():
        assert len(g.relations[name]) == 2 * count
    # Symmetric, no self-loops.
    for e in g.relations.values():
        assert not (e[:, 0] == e[:, 1]).any()
        n = g.num_nodes
        fwd = np.sort(e[:, 0] * n + e[:, 1])
        rev = np.sort(e[:, 1] * n + e[:, 0])
        assert np.array_equal(fwd, rev)


def test_amazon_unlabeled_nodes_have_no_fraud():
    cfg = _cfg("amazon")
    _require(cfg)
    g = load_graph(cfg)
    assert not g.labeled[:3305].any() and g.labeled[3305:].all()
    assert g.y[:3305].sum() == 0


def test_missing_file_raises():
    cfg = _cfg("amazon")
    cfg = OmegaConf.merge(cfg, {"path": "data/raw/nope.mat"})
    with pytest.raises(FileNotFoundError, match="nope.mat"):
        load_graph(cfg)


def test_wrong_expected_stat_raises():
    cfg = _cfg("amazon")
    _require(cfg)
    cfg = OmegaConf.merge(cfg, {"expected": {"num_features": 26}})
    with pytest.raises(ValueError, match="num_features"):
        load_graph(cfg)


def test_unsupported_format_raises():
    cfg = OmegaConf.merge(_cfg("amazon"), {"format": "csv"})
    with pytest.raises(ValueError, match="format"):
        load_graph(cfg)
