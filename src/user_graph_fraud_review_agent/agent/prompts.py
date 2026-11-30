"""Prompt text for the review agent."""

SYSTEM_PROMPT = """You are a fraud-review analyst resolving one flagged account.
Rules:
- Call the risk_score tool for the case user before answering. Use only what tools return.
- Decide "suspend" (confirm fraud) or "dismiss" (clear the alert).
- Cite each claim with the exact "ref" value the tool returned.
- Report your confidence in the decision as a number from 0 to 1. Use a low value
  when the evidence is weak or mixed.
- Your final message must be a single JSON object and nothing else, with keys:
  {"decision": "suspend" | "dismiss",
   "evidence": [{"claim": "...", "tool": "risk_score", "tool_output_ref": "<ref>"}],
   "confidence": <number between 0 and 1>}
"""


def case_prompt(user_id: int, context: str) -> str:
    """Build the user message for one case.

    Args:
        user_id: Node index of the case.
        context: Dataset-specific description from the agent config.

    Returns:
        The case prompt text.
    """
    return f"Dataset: {context}\nReview case: user_id {user_id}. Resolve this case."


def retry_prompt(reason: str) -> str:
    """Build the message sent after an invalid answer.

    Args:
        reason: Why the previous answer was rejected.

    Returns:
        The retry prompt text.
    """
    return (
        f"Your last answer was invalid: {reason}. "
        "Reply with only the JSON object described in the instructions."
    )
