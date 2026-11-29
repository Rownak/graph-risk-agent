"""Decision output schema shared by the CLI, E5 and the future endpoint."""

from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

Decision = Literal["suspend", "dismiss"]
Route = Literal["auto", "human", "rule"]


class Evidence(BaseModel):
    """One claim backed by a tool output.

    Attributes:
        claim: The statement made about the case.
        tool: Name of the tool that produced the supporting output.
        tool_output_ref: Stable reference to that tool output.
    """

    claim: str = Field(min_length=1)
    tool: str = Field(min_length=1)
    tool_output_ref: str = Field(min_length=1)


class LLMAnswer(BaseModel):
    """What the LLM must return as its final JSON answer.

    Attributes:
        decision: ``suspend`` or ``dismiss``.
        clause: Policy clause (unused in sprint 1, always dropped).
        evidence: At least one cited tool output.
        confidence: Self-reported confidence in [0, 1].
    """

    decision: Decision
    clause: str | None = None
    evidence: list[Evidence] = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)


class AgentOutput(BaseModel):
    """The full decision returned to callers.

    ``decision`` is null only when ``error`` is set, since an invalid LLM output
    gives nothing to report. An errored output can never be ``route = auto``.

    Attributes:
        user_id: Node index of the case.
        decision: ``suspend``, ``dismiss`` or null (error only).
        clause: Policy clause, null in sprint 1.
        evidence: Cited tool outputs.
        confidence: Confidence in [0, 1].
        route: ``auto``, ``human`` or ``rule``.
        model_id: Model (or rule source) that produced the decision.
        error: Error description, or null.
    """

    user_id: int
    decision: Decision | None
    clause: str | None = None
    evidence: list[Evidence] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    route: Route
    model_id: str
    error: str | None = None

    @model_validator(mode="after")
    def _check_error_rules(self) -> Self:
        """Enforce the null-decision and never-auto-on-error rules."""
        if self.decision is None and self.error is None:
            raise ValueError("decision may be null only when error is set")
        if self.error is not None and self.route == "auto":
            raise ValueError("an errored output can never be auto-resolved")
        return self
