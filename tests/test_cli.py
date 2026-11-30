import json

import pytest

from user_graph_fraud_review_agent.agent.schema import AgentOutput
from user_graph_fraud_review_agent.cli import main

ROWS = [
    (0, 0.01, "clear"),
    (1, 0.55, "review"),
    (2, 0.97, "block"),
    (3, 0.60, "review"),
]


@pytest.fixture
def scores(tmp_path):
    d = tmp_path / "amazon"
    d.mkdir()
    lines = ["user_id,score_raw,score_cal,band,split,model_id"]
    lines += [f"{i},{s},{s},{b},test,xgb_seed0" for i, s, b in ROWS]
    (d / "scores.csv").write_text("\n".join(lines) + "\n")
    return [f"split.dir={tmp_path}"]


class Stub:
    def __init__(self, confidence):
        self.confidence = confidence
        self.n = 0

    def converse(self, **kwargs):
        self.n += 1
        if self.n == 1:
            return {
                "output": {
                    "message": {
                        "role": "assistant",
                        "content": [
                            {
                                "toolUse": {
                                    "toolUseId": "t",
                                    "name": "risk_score",
                                    "input": {"user_id": 1},
                                }
                            }
                        ],
                    }
                }
            }
        body = {
            "decision": "suspend",
            "evidence": [
                {
                    "claim": "x",
                    "tool": "risk_score",
                    "tool_output_ref": "risk_score:amazon:1:xgb_seed0",
                }
            ],
            "confidence": self.confidence,
        }
        return {
            "output": {"message": {"role": "assistant", "content": [{"text": json.dumps(body)}]}}
        }


class ForbiddenClient:
    def converse(self, **kwargs):
        raise AssertionError("the agent must not be called for out-of-band users")


def run(capsys, argv, client):
    code = main(argv, client=client)
    return code, capsys.readouterr().out


@pytest.mark.parametrize("conf,route", [(0.9, "auto"), (0.8999, "human")])
def test_review_user_goes_through_agent_and_gate(capsys, scores, conf, route):
    code, out = run(capsys, ["1", *scores], Stub(conf))
    assert code == 0
    parsed = AgentOutput.model_validate_json(out)
    assert parsed.route == route and parsed.user_id == 1


@pytest.mark.parametrize("uid,decision", [(0, "dismiss"), (2, "suspend")])
def test_out_of_band_user_never_calls_agent(capsys, scores, uid, decision):
    code, out = run(capsys, [str(uid), *scores], ForbiddenClient())
    parsed = AgentOutput.model_validate_json(out)
    assert code == 0 and parsed.route == "rule" and parsed.decision == decision


def test_unknown_user_exits_nonzero(capsys, scores):
    assert main(["99999", *scores], client=ForbiddenClient()) == 2
    assert capsys.readouterr().out == ""


def test_missing_user_id_argument(capsys):
    assert main([], client=ForbiddenClient()) == 2
