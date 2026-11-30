import json

from omegaconf import OmegaConf

from user_graph_fraud_review_agent.agent.loop import run_agent
from user_graph_fraud_review_agent.config import CONFIG_DIR

CFG = OmegaConf.load(CONFIG_DIR / "agent" / "default.yaml")
TABLE = {7: {"user_id": 7, "score_cal": 0.55, "band": "review", "model_id": "xgb_seed0"}}
REF = "risk_score:amazon:7:xgb_seed0"


def tool_call(user_id=7):
    return {
        "output": {
            "message": {
                "role": "assistant",
                "content": [
                    {
                        "toolUse": {
                            "toolUseId": "t1",
                            "name": "risk_score",
                            "input": {"user_id": user_id},
                        }
                    }
                ],
            }
        }
    }


def text(payload):
    body = payload if isinstance(payload, str) else json.dumps(payload)
    return {"output": {"message": {"role": "assistant", "content": [{"text": body}]}}}


def answer(ref=REF, confidence=0.8):
    return {
        "decision": "suspend",
        "evidence": [{"claim": "score 0.55", "tool": "risk_score", "tool_output_ref": ref}],
        "confidence": confidence,
    }


class Stub:
    """Returns scripted responses in order; records the requests."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def converse(self, **kwargs):
        self.calls.append(kwargs)
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def run(stub):
    return run_agent(7, stub, CFG, TABLE, "amazon")


def test_tool_call_then_valid_answer():
    stub = Stub(tool_call(), text(answer()))
    out = run(stub)
    assert out.error is None and out.decision == "suspend" and out.confidence == 0.8
    assert out.evidence[0].tool_output_ref == REF
    # Messages: case, tool call, tool result, final answer (the list is shared with the stub).
    assert "toolResult" in stub.calls[1]["messages"][2]["content"][0]


def test_json_in_code_fence_is_accepted():
    out = run(Stub(tool_call(), text("```json\n" + json.dumps(answer()) + "\n```")))
    assert out.error is None


def test_invalid_json_twice_routes_human_with_error():
    out = run(Stub(tool_call(), text("not json"), text("still not json")))
    assert out.route == "human" and out.error.startswith("invalid_output") and out.decision is None


def test_retry_recovers_after_one_invalid_answer():
    out = run(Stub(tool_call(), text("oops"), text(answer())))
    assert out.error is None


def test_fabricated_ref_is_rejected():
    out = run(Stub(tool_call(), text(answer(ref="made_up")), text(answer(ref="made_up"))))
    assert out.error and "never returned" in out.error


def test_answer_without_calling_tool_is_rejected():
    out = run(Stub(text(answer()), text(answer())))
    assert out.error  # no ref was ever returned, so any cited ref is invalid


def test_client_failure_routes_human():
    out = run(Stub(RuntimeError("boom")))
    assert out.route == "human" and out.error == "bedrock_error: RuntimeError"


def test_out_of_range_confidence_is_invalid():
    out = run(Stub(tool_call(), text(answer(confidence=1.5)), text(answer(confidence=1.5))))
    assert out.error
