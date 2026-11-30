import pytest

from user_graph_fraud_review_agent.agent.schema import AgentOutput
from user_graph_fraud_review_agent.decision.gate import apply_gate, gate, rule_output

TAU = 0.9
TABLE = {
    1: {"user_id": 1, "score_cal": 0.05, "band": "clear", "model_id": "xgb_seed0"},
    2: {"user_id": 2, "score_cal": 0.95, "band": "block", "model_id": "xgb_seed0"},
    3: {"user_id": 3, "score_cal": 0.5, "band": "review", "model_id": "xgb_seed0"},
}


def test_gate_boundaries():
    assert gate(0.8999, TAU, None) == "human"
    assert gate(0.9, TAU, None) == "auto"
    assert gate(1.0, TAU, "invalid_output") == "human"


def test_apply_gate_sets_route():
    out = AgentOutput(user_id=3, decision="suspend", confidence=0.95, route="human", model_id="m")
    assert apply_gate(out, TAU).route == "auto"
    assert apply_gate(out.model_copy(update={"confidence": 0.5}), TAU).route == "human"


def test_rule_outputs():
    clear, block = rule_output(1, TABLE, "amazon"), rule_output(2, TABLE, "amazon")
    assert (clear.decision, clear.route, clear.confidence) == (
        "dismiss",
        "rule",
        pytest.approx(0.95),
    )
    assert (block.decision, block.route, block.confidence) == ("suspend", "rule", 0.95)
    assert block.evidence[0].tool_output_ref == "risk_score:amazon:2:xgb_seed0"


def test_rule_output_rejects_review_band():
    with pytest.raises(ValueError):
        rule_output(3, TABLE, "amazon")
