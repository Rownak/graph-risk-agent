from user_graph_fraud_review_agent.agent.tools import RISK_SCORE_SPEC, load_scores, risk_score

TABLE = {7: {"user_id": 7, "score_cal": 0.512345, "band": "review", "model_id": "xgb_seed0"}}


def test_known_user():
    out = risk_score(7, TABLE, "amazon")
    assert out == {
        "user_id": 7,
        "score_cal": 0.5123,
        "band": "review",
        "model_id": "xgb_seed0",
        "ref": "risk_score:amazon:7:xgb_seed0",
    }
    assert out == risk_score(7, TABLE, "amazon")  # stable ref


def test_unknown_user_is_structured_error():
    assert risk_score(8, TABLE, "amazon")["error"] == "unknown_user"


def test_tool_spec_shape():
    assert RISK_SCORE_SPEC["name"] == "risk_score"
    assert RISK_SCORE_SPEC["inputSchema"]["json"]["required"] == ["user_id"]


def test_load_scores_roundtrip(tmp_path):
    p = tmp_path / "s.csv"
    p.write_text(
        "user_id,score_raw,score_cal,band,split,model_id\n7,0.4,0.5,review,val,xgb_seed0\n"
    )
    t = load_scores(p)
    assert t[7]["score_cal"] == 0.5 and t[7]["band"] == "review"
