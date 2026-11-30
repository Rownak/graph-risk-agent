import numpy as np
import pytest

from user_graph_fraud_review_agent.config import compose_config
from user_graph_fraud_review_agent.data.load import REPO_ROOT, load_graph
from user_graph_fraud_review_agent.data.splits import get_splits, make_splits

RATIOS = (0.4, 0.2, 0.4)


def _rate(g, idx):
    return g.y[idx].mean()


def test_disjoint_cover_labeled_only(synthetic_graph):
    g = synthetic_graph
    s = make_splits(g, 0, RATIOS)
    allidx = np.concatenate([s.train, s.val, s.test])
    assert len(allidx) == len(set(allidx)) == int(g.labeled.sum())
    assert g.labeled[allidx].all()


def test_ratios_and_stratification(synthetic_graph):
    g = synthetic_graph
    s = make_splits(g, 0, RATIOS)
    n = int(g.labeled.sum())
    assert abs(len(s.train) - 0.4 * n) <= 2 and abs(len(s.val) - 0.2 * n) <= 2
    rates = [_rate(g, i) for i in (s.train, s.val, s.test)]
    assert max(rates) - min(rates) <= 0.01  # small synthetic set, looser than real data


def test_deterministic_and_seeds_differ(synthetic_graph):
    a, b = make_splits(synthetic_graph, 1, RATIOS), make_splits(synthetic_graph, 1, RATIOS)
    c = make_splits(synthetic_graph, 2, RATIOS)
    assert np.array_equal(a.train, b.train) and np.array_equal(a.test, b.test)
    assert not np.array_equal(a.train, c.train)


def test_saved_and_reloaded_not_regenerated(synthetic_graph, tmp_path):
    cfg = compose_config().split
    s1 = get_splits(synthetic_graph, 0, cfg, root=tmp_path)
    path = tmp_path / cfg.dir / "synthetic" / "splits" / "seed_0.npz"
    assert path.exists()
    # Overwrite with a recognizable marker; a reload must return it unchanged.
    np.savez(path, train=s1.test, val=s1.val, test=s1.train)
    s2 = get_splits(synthetic_graph, 0, cfg, root=tmp_path)
    assert np.array_equal(s2.train, s1.test)


def test_stale_saved_split_raises(synthetic_graph, tmp_path):
    cfg = compose_config().split
    get_splits(synthetic_graph, 0, cfg, root=tmp_path)
    path = tmp_path / cfg.dir / "synthetic" / "splits" / "seed_0.npz"
    np.savez(path, train=np.arange(3), val=np.arange(3), test=np.arange(3))
    with pytest.raises(ValueError, match="does not match"):
        get_splits(synthetic_graph, 0, cfg, root=tmp_path)


def test_real_amazon_fraud_rates_within_half_point():
    cfg = compose_config()
    if not (REPO_ROOT / cfg.data.path).exists():
        pytest.skip("Amazon.mat not present")
    g = load_graph(cfg.data)
    for seed in cfg.split.seeds:
        s = make_splits(g, seed, RATIOS)
        rates = [_rate(g, i) for i in (s.train, s.val, s.test)]
        assert max(rates) - min(rates) <= 0.005
        assert g.labeled[np.concatenate([s.train, s.val, s.test])].all()
