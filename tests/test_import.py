import user_graph_fraud_review_agent
from user_graph_fraud_review_agent.config import compose_config


def test_import():
    assert user_graph_fraud_review_agent.__version__


def test_compose_default_and_override():
    assert compose_config().data.name == "amazon"
    assert compose_config(["dataset=yelpchi"]).data.name == "yelpchi"
