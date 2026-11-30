# Spec: agent: V1 (sprint-1 contracts)
Status: approved

## Objective
Resolve a review-band case with an LLM on Bedrock that calls one tool (`risk_score`) and returns a schema-valid decision with cited evidence and a confidence. The confidence gate (in `decision`) then routes it. V1 proves the loop, the output schema and the failure handling. The policy document, the other three tools and the E5 evaluation are deferred to sprint 3.

## Validation protocol
No hypothesis in sprint 1. The check is operational (H6 groundwork): 20 review-band cases from the val split, with a fixed sample seed so test cases stay unused for E5. Pass: 20 of 20 outputs validate, or every failure is routed to `human` with `error` set. The counts, p50 latency and approximate cost go in the execution log. It is not a reported result.

## Interfaces
- **Output schema** (pydantic, shared by the CLI, E5 and the endpoint):
  - `user_id: int`
  - `decision: "suspend" | "dismiss"`, or null only when `error` is set (approved: there is no decision to report when the output is invalid)
  - `clause: str | None` (always null in sprint 1)
  - `evidence: list[{claim: str, tool: str, tool_output_ref: str}]`
  - `confidence: float` in [0, 1]
  - `route: "auto" | "human" | "rule"`
  - `model_id: str`
  - `error: str | None`
  - An unknown decision, an out-of-range confidence, evidence without a `tool_output_ref`, a null decision without `error`, or `route = auto` with `error` set is rejected. A valid LLM answer must also cite at least one evidence item.
- **Tool `risk_score(user_id) -> dict`** is a pure function over the scores table: `{user_id, score_cal, band, model_id, ref}`, or `{error: "unknown_user"}`. `ref` is stable, `risk_score:<dataset>:<user_id>:<model_id>`. It exposes a Bedrock tool spec (name, description, input schema).
- **Bedrock client:** `converse(messages, tools, system) -> response` over `boto3` `bedrock-runtime` Converse. The model is **Amazon Nova Micro**. The model ID (default `us.amazon.nova-micro-v1:0`), region and (optional) AWS profile name come from `configs/agent/default.yaml`. Nova Micro supports tool use through Converse and is text-only, which is enough for this task. Inference settings (`temperature: 0`, `max_tokens`) are in the same config. Credentials come from the environment or the AWS profile, never from the repo.
- **Agent loop:** `run_agent(user_id, client, tools) -> AgentOutput`.
  1. Send the case.
  2. Execute the tool calls.
  3. Parse the final JSON answer.
  4. On an invalid answer, retry once.
  5. If it is still invalid, return `route = human` with `error` set, never `auto`.
  - Every `evidence[].tool_output_ref` must match a ref the tool returned in that run. Otherwise the answer is invalid.
- **Confidence in sprint 1** is the model's self-reported number, provisional. E5 measures whether it is useful, and the gate does not trust it beyond τ.
- **Dataset-specific text** (what the relations mean) is read from the agent config, never hard-coded in the prompt module.

## Commands
- `uv run pytest tests/agent` (stubbed client)
- `uv run pytest -m live tests/agent/test_bedrock_smoke.py` (one live call)
- `uv run score-case <id> dataset=amazon` (CLI, joins `decision`)
- Lint: `uv run ruff check .`

## Project structure
`src/user_graph_fraud_review_agent/agent/{schema,tools,bedrock,loop,prompts}.py`, `src/user_graph_fraud_review_agent/cli.py`, `configs/agent/default.yaml`, `tests/agent/`.

## Code style
Pydantic models for every boundary. Google-style docstrings. The prompt text lives in `prompts.py` as constants, with no f-string logic that builds tool output.

```python
class Evidence(BaseModel):
    claim: str
    tool: str
    tool_output_ref: str = Field(min_length=1)
```

## Testing strategy
Unit tests use a stubbed Bedrock client: a tool call then a valid answer, invalid JSON twice, and an answer citing a ref the tool never returned. One `@pytest.mark.live` test makes a real Converse call and is skipped by default. The CLI test covers a review-band user, an out-of-band user (no agent call), and an unknown or unlabeled ID (nonzero exit).

## Boundaries
- Always: validate every LLM output against the schema. Route to `human` on any error. Keep the tool's evidence limited to the scores table (train-labels-only in later tools).
- Ask first: schema changes, new tools, a new model, anything that would send case data beyond the Bedrock call. Any new dependency.
- Never: commit credentials or `.env`. Auto-resolve an invalid or errored output. Let the LLM see val or test labels.

## Success criteria
- A stubbed run yields a schema-valid decision, and invalid output twice yields `human` with `error`
- All evidence refs match tool outputs from the same run
- One live Converse call returns a tool-use block
- 20 live cases: 20 of 20 valid, or every failure routed to `human` with `error`
- `score-case` prints one valid JSON object, exits nonzero on an unknown or unlabeled ID, and makes no LLM call for an out-of-band user

## Out of scope (deferred)
- Policy document and `clause`: sprint 3
- Tools: neighborhood evidence, ring summary, policy lookup: sprint 3
- The no-tools LLM and score-only agent variants, the τ sweep and the faithfulness audit (E5): sprint 3
- Using LLM output for anything but the case decision
- Deployment (AgentCore, Lambda): sprint 4

## Open questions
1. Which region and AWS profile should be used, and is Nova Micro access enabled in that account? The config defaults are `model_id: us.amazon.nova-micro-v1:0` (cross-region inference profile) and `region: us-east-1`. The live smoke test (task 1.1.3) needs your confirmation. Use `amazon.nova-micro-v1:0` instead if you call it in a single region without a profile.
2. Nova Micro is a small, text-only model, so it may follow the JSON schema and the evidence-ref rule less reliably than a larger model. V1 accepts this: the schema validation, the one retry and the `human` fallback exist for that case. If the 20-case check shows many failures, report it as a finding and ask before switching models.
3. Is self-reported confidence acceptable for sprint 1, given that its quality is measured only in sprint 3?
