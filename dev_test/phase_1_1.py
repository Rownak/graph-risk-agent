import logging

from graph_risk_agent.config import compose_config
from graph_risk_agent.data.load import load_graph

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
