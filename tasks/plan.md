# Implementation Plan: graph-risk-agent MVP
Status: draft, awaiting review
Source specs: `spec/capability-map.md` (proposed, not yet approved), `docs/intent/graph-risk-agent-mvp.md`, `docs/project_description.md`
Module specs `spec/SPEC-{data,models,decision,agent,deploy}.md` are not written yet. See Open questions.

## Overview
We are building a fraud-review pipeline in five vertical sprints. A GNN or XGBoost model scores every user. Scores are calibrated, review-band cases go to an LLM agent, and a confidence gate decides between auto-resolving a case and routing it to a human. Sprint 1 runs that whole path locally with the thinnest parts: XGBoost, isotonic calibration, a 1-tool agent and a fixed τ. Sprint 2 swaps in the best GNN and produces E1–E3. Sprint 3 adds the 4-tool agent, cost-based thresholds, E4 and E5. Sprint 4 puts the same workflow behind an AWS endpoint. Sprint 5 is the write-up and demo. Each sprint keeps `score-case` working.

## Architecture decisions
- **Package layout:** `src/graph_risk_agent/{data,models,decision,agent,deploy}`, mirroring the capability map, so each module spec maps to one subpackage.
- **Configs in TOML** (`configs/*.toml`, read with stdlib `tomllib`). This avoids a YAML dependency.
- **User IDs are DGL node indices** (int 0…N−1). `score-case` takes an int.
- **The scores table is a local CSV in sprints 1–3** (`artifacts/scores.csv`). Each row has the shape of a future DynamoDB item, so sprint 4 can load it without changing the schema.
- **One serving model.** The seed-0 model serves `score-case`. All five seeds are used only for reported metrics.
- **The sprint-1 band and τ are provisional config values.** Sprint 3 replaces the band with E4's cost-optimized band at the fixed K, and replaces τ with the value chosen in E5's validation sweep.
- **Bedrock is called through `boto3` Converse with tool use.** Lambda already ships this client, so sprint 4 needs no new LLM library. The model ID lives in config (Sonnet 5.5, with Haiku 5.5 as an optional comparison).
- **E5 runs against the local agent** (sprint 3, before deploy). The endpoint is only smoke-tested in sprint 4. This answers open question 1 in the capability map.
- **Tools are pure Python functions.** Lambda handlers in sprint 4 are thin wrappers around them.

## Sprints
| Sprint | Days | Outcome (a user can…) | Status | End-to-end command | File |
|---|---|---|---|---|---|
| 1 (MVP) | 1 | run `score-case <user_id>` locally and get a JSON decision: XGBoost score, calibrated, a 1-tool agent, confidence gate | not started | `make train && uv run score-case <band_user_id>` → schema-valid JSON with `route` = `auto` or `human` | sprint-1.md |
| 2 | 2–3 | get the same decision from the best GNN, with E1–E3 results in `results/` | not started | `make eval EXP=e1,e2,e3 && uv run score-case <id> --model best` | sprint-2.md |
| 3 | 4 | get decisions from the full 4-tool agent with cost-based thresholds, with E4–E5 results | not started | `make eval EXP=e4,e5 && uv run score-case <id>` → JSON with clause and cited evidence | sprint-3.md |
| 4 | 5 | call the same workflow through the deployed AWS endpoint | not started | `make deploy && make smoke-test` (POST user ID → same JSON as local) | sprint-4.md |
| 5 | 6 | read the README and model card, and watch the demo recording | not started | `make test && make eval EXP=all` from a clean clone; README, `docs/model-card.md` and the demo link exist | sprint-5.md |

## Risks and mitigations
| Risk | Impact | Mitigation |
|---|---|---|
| DGL has no working Windows / Python 3.11 wheel | The data load blocks everything | Task 1.1.2 is the first real task. Fallback: load `Amazon.mat` (CARE-GNN repo) with `scipy.io`, which has the same features, labels and relations. Run DGL under WSL only if the GNN needs it |
| Bedrock model access or region is not enabled for Sonnet 5.5 | No agent | Task 1.1.3 makes one live call on day 1. If it fails, request access immediately and use Haiku 5.5 in the meantime |
| The LLM returns invalid JSON | `score-case` fails | Schema validation with one retry, then route to `human` with an error flag. Never auto-resolve an invalid output |
| Leakage through neighbor labels | Inflated E5 precision | `train_label_view()` masks val and test. A unit test asserts that no val or test label is visible to the tools |
| CARE-GNN does not run on current libraries | H1 is delayed | First half of day 2 is the timebox, then fall back to relation-wise GraphSAGE with attention (sprint 2) |
| AWS slips on day 5 | No endpoint | Drop AgentCore and run one Lambda behind API Gateway (sprint 4) |
| Few cases clear 99% precision | Weak headline | Report the full curve with Wilson CIs. This is already decided |

## Proposed dependencies (needs approval, per CLAUDE.md)
- **Sprint 1 runtime:** `numpy`, `scipy`, `scikit-learn`, `xgboost`, `boto3`, `pydantic` (output schema), and `dgl` + `torch` if task 1.1.2 shows they install.
- **Dev:** `ruff`, `pytest`.
- **Later sprints:** a CDK library in sprint 4, `matplotlib` for plots in sprint 2. These will be asked about when those sprints are detailed.

## Open questions
1. **The specs are missing.** The capability map is still `proposed`, and no `SPEC-<module>.md` exists, but CLAUDE.md requires an approved spec before code. I propose approving the map and then writing `SPEC-data`, `SPEC-decision` and `SPEC-agent` (at least the sprint-1 contracts) before sprint 1 starts. `SPEC-models` and `SPEC-deploy` can wait until before sprints 2 and 4.
2. **The source-of-truth path doesn't match.** CLAUDE.md points to `docs/project-description.md`, but the file is `docs/project_description.md`. Rename the file or fix CLAUDE.md?
3. **Sprint-1 provisional values:** review band 0.3 ≤ s < 0.8 on calibrated score, and τ = 0.9. OK as placeholders?
4. **Capability map question 2** (one `models` module vs a separate `gnn` module) is still open. The plan assumes one module.
