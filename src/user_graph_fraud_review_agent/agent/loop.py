"""Converse tool-use loop for one review case."""

import json
import logging
from typing import Any

from omegaconf import DictConfig
from pydantic import ValidationError

from user_graph_fraud_review_agent.agent.bedrock import converse, tool_use_blocks
from user_graph_fraud_review_agent.agent.prompts import SYSTEM_PROMPT, case_prompt, retry_prompt
from user_graph_fraud_review_agent.agent.schema import AgentOutput, LLMAnswer
from user_graph_fraud_review_agent.agent.tools import RISK_SCORE_SPEC, ScoresTable, risk_score

logger = logging.getLogger(__name__)

MAX_INVALID_ANSWERS = 2  # the first answer plus one retry


def error_output(user_id: int, model_id: str, error: str) -> AgentOutput:
    """Build a human-routed output for a failed run (never auto)."""
    return AgentOutput(
        user_id=user_id,
        decision=None,
        confidence=0.0,
        route="human",
        model_id=model_id,
        error=error,
    )


def parse_answer(text: str, valid_refs: set[str]) -> LLMAnswer:
    """Parse and validate the LLM's final answer.

    Args:
        text: The model's final text.
        valid_refs: Refs the tool actually returned in this run.

    Returns:
        The validated answer.

    Raises:
        ValueError: If the text is not valid JSON for the schema, or any evidence
            cites a ref the tool did not return in this run.
    """
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object found")
    try:
        answer = LLMAnswer.model_validate(json.loads(text[start : end + 1]))
    except (json.JSONDecodeError, ValidationError) as e:
        raise ValueError(str(e).replace("\n", " ")[:300]) from e
    bad = [ev.tool_output_ref for ev in answer.evidence if ev.tool_output_ref not in valid_refs]
    if bad:
        raise ValueError(f"evidence cites refs the tool never returned: {bad}")
    return answer


def _run_tool(call: dict, table: ScoresTable, dataset: str) -> dict:
    """Execute one tool call and return a Converse ``toolResult`` content block."""
    if call["name"] != RISK_SCORE_SPEC["name"]:
        result, status = {"error": f"unknown_tool: {call['name']}"}, "error"
    else:
        try:
            result = risk_score(int(call["input"]["user_id"]), table, dataset)
            status = "error" if "error" in result else "success"
        except (KeyError, TypeError, ValueError):
            result, status = {"error": "bad_tool_input"}, "error"
    return {
        "toolResult": {
            "toolUseId": call["toolUseId"],
            "content": [{"json": result}],
            "status": status,
        }
    }


def run_agent(
    user_id: int, client: Any, cfg: DictConfig, table: ScoresTable, dataset: str
) -> AgentOutput:
    """Resolve one review case with the LLM and the ``risk_score`` tool.

    Runs the tool-use loop, validates the final JSON against the schema and the
    refs the tool returned, retries once on an invalid answer, and otherwise
    returns a ``human``-routed error output. The returned ``route`` is a
    placeholder (``human``); the confidence gate sets the final route.

    Args:
        user_id: Node index of the case.
        client: A ``bedrock-runtime`` client (or a stub).
        cfg: The agent config.
        table: The scores table.
        dataset: Dataset name.

    Returns:
        A schema-valid :class:`AgentOutput`.
    """
    context = cfg.dataset_context.get(dataset, "")
    messages: list[dict] = [{"role": "user", "content": [{"text": case_prompt(user_id, context)}]}]
    refs: set[str] = set()
    invalid = 0
    for _ in range(cfg.max_turns):
        try:
            response = converse(client, cfg, messages, [RISK_SCORE_SPEC], SYSTEM_PROMPT)
        except Exception as e:  # noqa: BLE001 - any client failure must fall back to human
            logger.warning("Bedrock call failed: %s", e)
            return error_output(user_id, cfg.model_id, f"bedrock_error: {type(e).__name__}")
        message = response["output"]["message"]
        messages.append(message)

        calls = tool_use_blocks(response)
        if calls:
            results = [_run_tool(c, table, dataset) for c in calls]
            for r in results:
                ref = r["toolResult"]["content"][0]["json"].get("ref")
                if ref:
                    refs.add(ref)
            messages.append({"role": "user", "content": results})
            continue

        text = "".join(b.get("text", "") for b in message["content"])
        try:
            answer = parse_answer(text, refs)
        except ValueError as e:
            invalid += 1
            if invalid >= MAX_INVALID_ANSWERS:
                return error_output(user_id, cfg.model_id, f"invalid_output: {e}")
            messages.append({"role": "user", "content": [{"text": retry_prompt(str(e))}]})
            continue
        return AgentOutput(
            user_id=user_id,
            decision=answer.decision,
            clause=None,  # no policy document in sprint 1
            evidence=answer.evidence,
            confidence=answer.confidence,
            route="human",
            model_id=cfg.model_id,
        )
    return error_output(user_id, cfg.model_id, "max_turns_exceeded")
