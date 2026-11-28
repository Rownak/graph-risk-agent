"""Thin wrapper over the Bedrock Converse API with tool use."""

from typing import Any

import boto3
from omegaconf import DictConfig


def make_client(cfg: DictConfig) -> Any:
    """Create a ``bedrock-runtime`` boto3 client from the agent config.

    Args:
        cfg: The agent config (``region`` and optional ``profile``).

    Returns:
        A boto3 ``bedrock-runtime`` client. Credentials come from the standard
        AWS chain (environment or profile), never from the repo.
    """
    session = boto3.Session(profile_name=cfg.profile, region_name=cfg.region)
    return session.client("bedrock-runtime")


def converse(
    client: Any,
    cfg: DictConfig,
    messages: list[dict],
    tools: list[dict] | None = None,
    system: str | None = None,
) -> dict:
    """Make one Converse call.

    Args:
        client: A ``bedrock-runtime`` client (or a stub with a ``converse`` method).
        cfg: The agent config (model ID and inference settings).
        messages: Converse messages.
        tools: Bedrock ``toolSpec`` dicts, or None for no tools.
        system: Optional system prompt.

    Returns:
        The raw Converse response dict.
    """
    kwargs: dict[str, Any] = {
        "modelId": cfg.model_id,
        "messages": messages,
        "inferenceConfig": {"temperature": cfg.temperature, "maxTokens": cfg.max_tokens},
    }
    if system:
        kwargs["system"] = [{"text": system}]
    if tools:
        kwargs["toolConfig"] = {"tools": [{"toolSpec": t} for t in tools]}
    return client.converse(**kwargs)


def tool_use_blocks(response: dict) -> list[dict]:
    """Extract ``toolUse`` blocks from a Converse response.

    Args:
        response: A Converse response dict.

    Returns:
        The list of ``toolUse`` dicts (``toolUseId``, ``name``, ``input``), possibly empty.
    """
    content = response.get("output", {}).get("message", {}).get("content", [])
    return [block["toolUse"] for block in content if "toolUse" in block]
