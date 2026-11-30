"""Confidence gate and rule actions for out-of-band users."""

from user_graph_fraud_review_agent.agent.schema import AgentOutput, Evidence
from user_graph_fraud_review_agent.agent.tools import ScoresTable, risk_score


def gate(confidence: float, tau: float, error: str | None) -> str:
    """Decide the route for an agent output.

    Args:
        confidence: The output's confidence.
        tau: Confidence threshold.
        error: The output's error, if any.

    Returns:
        ``"auto"`` only for an error-free output with ``confidence >= tau``,
        otherwise ``"human"``.
    """
    return "auto" if error is None and confidence >= tau else "human"


def apply_gate(output: AgentOutput, tau: float) -> AgentOutput:
    """Return a copy of ``output`` with the gate's route applied."""
    return output.model_copy(update={"route": gate(output.confidence, tau, output.error)})


def rule_output(user_id: int, table: ScoresTable, dataset: str) -> AgentOutput:
    """Resolve an out-of-band user by rule, with no LLM call.

    ``clear`` gives ``dismiss`` and ``block`` gives ``suspend``. The confidence is
    the calibrated probability that the action is correct.

    Args:
        user_id: Node index (must be in the table and not in the review band).
        table: The scores table.
        dataset: Dataset name.

    Returns:
        An :class:`AgentOutput` with ``route = "rule"``.

    Raises:
        ValueError: If the user is in the review band (needs the agent).
    """
    info = risk_score(user_id, table, dataset)
    band = info["band"]
    if band == "review":
        raise ValueError("review-band users need the agent")
    suspend = band == "block"
    return AgentOutput(
        user_id=user_id,
        decision="suspend" if suspend else "dismiss",
        evidence=[
            Evidence(
                claim=f"Calibrated score {info['score_cal']} is in the {band} band.",
                tool="risk_score",
                tool_output_ref=info["ref"],
            )
        ],
        confidence=info["score_cal"] if suspend else 1.0 - info["score_cal"],
        route="rule",
        model_id=f"rule:{info['model_id']}",
    )
