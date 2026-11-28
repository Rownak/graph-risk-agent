import graph_risk_agent
from graph_risk_agent.config import compose_config


def test_import():
    assert graph_risk_agent.__version__


def test_compose_default_and_override():
    assert compose_config().data.name == "amazon"
    assert compose_config(["dataset=yelpchi"]).data.name == "yelpchi"
