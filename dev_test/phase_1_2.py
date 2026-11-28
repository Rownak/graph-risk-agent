from graph_risk_agent.config import compose_config
from graph_risk_agent.data.label_view import train_label_view
from graph_risk_agent.data.load import load_graph
from graph_risk_agent.data.splits import get_splits

cfg = compose_config()
g = load_graph(cfg.data)
print("seed train val test fraud_rates(train,val,test) visible_labels")
for seed in cfg.split.seeds:
    s = get_splits(g, seed, cfg.split)
    rates = [round(float(g.y[i].mean()), 4) for i in (s.train, s.val, s.test)]
    view = train_label_view(g, s)
    print(seed, len(s.train), len(s.val), len(s.test), rates, int((view >= 0).sum()))
