import pytest
from pydantic import ValidationError

from user_graph_fraud_review_agent.agent.schema import AgentOutput

EV = {"claim": "c", "tool": "risk_score", "tool_output_ref": "r1"}


def make(**kw):
    base = {
        "user_id": 1,
        "decision": "suspend",
        "evidence": [EV],
        "confidence": 0.9,
        "route": "human",
        "model_id": "m",
    }
    return AgentOutput(**{**base, **kw})


def test_valid_output():
    assert make().decision == "suspend"


@pytest.mark.parametrize("conf", [-0.01, 1.01])
def test_rejects_out_of_range_confidence(conf):
    with pytest.raises(ValidationError):
        make(confidence=conf)


def test_rejects_unknown_decision():
    with pytest.raises(ValidationError):
        make(decision="ban")


@pytest.mark.parametrize("bad", [{"claim": "c", "tool": "t"}, {**EV, "tool_output_ref": ""}])
def test_rejects_evidence_without_tool_ref(bad):
    with pytest.raises(ValidationError):
        make(evidence=[bad])


def test_null_decision_requires_error():
    with pytest.raises(ValidationError):
        make(decision=None)
    assert make(decision=None, error="invalid_output", evidence=[]).error


def test_error_can_never_be_auto():
    with pytest.raises(ValidationError):
        make(decision=None, error="x", route="auto")
