"""``score-case`` command: resolve one user and print the decision as JSON."""

import sys
from typing import Any

from user_graph_fraud_review_agent.agent.bedrock import make_client
from user_graph_fraud_review_agent.agent.loop import run_agent
from user_graph_fraud_review_agent.agent.tools import load_scores, risk_score
from user_graph_fraud_review_agent.config import artifact_dir, compose_config
from user_graph_fraud_review_agent.decision.gate import apply_gate, rule_output


def main(argv: list[str] | None = None, client: Any = None) -> int:
    """Run ``score-case <user_id> [hydra overrides]``.

    Review-band users go to the agent and then the confidence gate. Out-of-band
    users get the band's rule action with no LLM call.

    Args:
        argv: Arguments; defaults to ``sys.argv[1:]``.
        client: Optional Bedrock client (a stub in tests). Created lazily, only
            when the agent is actually needed.

    Returns:
        Process exit code: 0 on success, 2 for a bad or unknown user ID.
    """
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or not argv[0].lstrip("-").isdigit():
        print("usage: score-case <user_id> [dataset=amazon ...]", file=sys.stderr)
        return 2
    user_id, overrides = int(argv[0]), argv[1:]
    cfg = compose_config(overrides)
    table = load_scores(artifact_dir(cfg, "scores.csv"))
    dataset = cfg.data.name

    if "error" in risk_score(user_id, table, dataset):
        print(f"unknown or unlabeled user_id {user_id}", file=sys.stderr)
        return 2

    if table[user_id]["band"] == "review":
        client = client or make_client(cfg.agent)
        output = apply_gate(run_agent(user_id, client, cfg.agent, table, dataset), cfg.agent.tau)
    else:
        output = rule_output(user_id, table, dataset)
    print(output.model_dump_json(indent=2))
    return 0


def entry() -> None:
    """Console-script entry point."""
    sys.exit(main())
