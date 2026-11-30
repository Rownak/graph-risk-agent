import logging

from user_graph_fraud_review_agent.config import compose_config
from user_graph_fraud_review_agent.data.load import load_graph

logging.basicConfig(level=logging.INFO, format="%(message)s")

for dataset in ["amazon", "yelpchi"]:
    cfg = compose_config([f"dataset={dataset}"]).data
    g = load_graph(cfg)
    print(
        dataset,
        g.num_nodes,
        g.x.shape,
        int(g.labeled.sum()),
        {k: len(v) for k, v in g.relations.items()},
    )
