"""Live 20-case run: review-band val users through the agent and the gate.

Usage: uv run python -m dev_test.phase_1_5 --n 20
"""

import argparse
import csv
import statistics
import time
from collections import Counter

import numpy as np

from user_graph_fraud_review_agent.agent.bedrock import make_client
from user_graph_fraud_review_agent.agent.loop import run_agent
from user_graph_fraud_review_agent.agent.tools import load_scores
from user_graph_fraud_review_agent.config import artifact_dir, compose_config
from user_graph_fraud_review_agent.decision.gate import apply_gate

# Approximate Nova Micro on-demand prices in USD per 1M tokens (from memory; check current pricing).
PRICE_IN, PRICE_OUT = 0.035, 0.14

parser = argparse.ArgumentParser()
parser.add_argument("--n", type=int, default=20)
args = parser.parse_args()

cfg = compose_config()
table = load_scores(artifact_dir(cfg, "scores.csv"))
# Val only, so test cases stay unused for E5. Fixed sample seed.
pool = sorted(
    r["user_id"]
    for r in csv.DictReader(open(artifact_dir(cfg, "scores.csv")))
    if r["band"] == "review" and r["split"] == "val"
)
ids = np.random.default_rng(0).choice(pool, size=min(args.n, len(pool)), replace=False)


class Recorder:
    """Wraps the Bedrock client to count tokens and time each case."""

    def __init__(self, client):
        self.client, self.tokens_in, self.tokens_out = client, 0, 0

    def converse(self, **kw):
        r = self.client.converse(**kw)
        self.tokens_in += r["usage"]["inputTokens"]
        self.tokens_out += r["usage"]["outputTokens"]
        return r


rec = Recorder(make_client(cfg.agent))
latencies, outs = [], []
for uid in ids:
    t0 = time.perf_counter()
    out = apply_gate(run_agent(int(uid), rec, cfg.agent, table, cfg.data.name), cfg.agent.tau)
    latencies.append(time.perf_counter() - t0)
    outs.append(out)
    print(uid, out.decision, out.confidence, out.route, out.error)

valid = sum(o.error is None for o in outs)
errors_ok = all(o.route == "human" for o in outs if o.error)
cost = rec.tokens_in / 1e6 * PRICE_IN + rec.tokens_out / 1e6 * PRICE_OUT
print(f"\ncases={len(outs)} valid={valid} errors_all_human={errors_ok}")
print(
    "routes:",
    dict(Counter(o.route for o in outs)),
    "decisions:",
    dict(Counter(o.decision for o in outs)),
)
print(
    f"p50 latency {statistics.median(latencies):.2f}s, "
    f"tokens in/out {rec.tokens_in}/{rec.tokens_out}, "
    f"approx cost ${cost:.5f}"
)
print("confidences:", sorted(round(o.confidence, 2) for o in outs))
