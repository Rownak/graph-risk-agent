import numpy as np

from user_graph_fraud_review_agent.data.label_view import train_label_view
from user_graph_fraud_review_agent.data.splits import make_splits


def test_only_train_labels_visible(synthetic_graph):
    g = synthetic_graph
    s = make_splits(g, 0, (0.4, 0.2, 0.4))
    view = train_label_view(g, s)
    assert view.dtype == np.int8
    assert (view[s.val] == -1).all() and (view[s.test] == -1).all()
    assert (view[~g.labeled] == -1).all()
    assert np.array_equal(view[s.train], g.y[s.train])
    assert set(np.unique(view)) <= {-1, 0, 1}
