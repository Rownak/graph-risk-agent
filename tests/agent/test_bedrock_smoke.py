import pytest
from omegaconf import OmegaConf

from user_graph_fraud_review_agent.agent.bedrock import converse, make_client, tool_use_blocks
from user_graph_fraud_review_agent.config import CONFIG_DIR

CFG = OmegaConf.load(CONFIG_DIR / "agent" / "default.yaml")

PING_TOOL = {
    "name": "ping",
    "description": "Returns pong. Call it whenever the user asks you to ping.",
    "inputSchema": {"json": {"type": "object", "properties": {}}},
}


class StubClient:
    def __init__(self):
        self.kwargs = None

    def converse(self, **kwargs):
        self.kwargs = kwargs
        return {
            "output": {
                "message": {
                    "role": "assistant",
                    "content": [{"toolUse": {"toolUseId": "t1", "name": "ping", "input": {}}}],
                }
            }
        }


def test_converse_builds_request_and_parses_tool_use():
    stub = StubClient()
    resp = converse(stub, CFG, [{"role": "user", "content": [{"text": "ping"}]}], tools=[PING_TOOL])
    assert stub.kwargs["modelId"] == CFG.model_id
    assert stub.kwargs["toolConfig"]["tools"][0]["toolSpec"]["name"] == "ping"
    assert tool_use_blocks(resp)[0]["name"] == "ping"


@pytest.mark.live
def test_live_tool_use():
    client = make_client(CFG)
    resp = converse(
        client,
        CFG,
        [{"role": "user", "content": [{"text": "Please ping."}]}],
        tools=[PING_TOOL],
    )
    assert tool_use_blocks(resp), resp
