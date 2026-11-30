# Capability map: user-graph-fraud-review-agent MVP

Status: approved
Sources: `docs/project_description.md`, `docs/intent/user-graph-fraud-review-agent-mvp.md`

Build order: `data → models → decision → agent → deploy`

| Module id | Responsibility | Experiments / hypotheses | Depends on |
|---|---|---|---|
| `data` | Load `FraudAmazonDataset` and verify its stats on load. Build the stratified 40/20/40 splits for 5 seeds. Expose a train-labels-only view of the graph for agent tools. Compute per-relation homophily and the neighbor-aggregate features. | Supports E1–E3 | — |
| `models` | Train and tune the six baselines (LR, XGBoost, XGBoost + graph features, GCN on merged graph, per-relation GraphSAGE, CARE-GNN with day-2 timebox and fallback). Produce raw per-node scores for every seed. Run E1 (main comparison), E2 (relation ablation) and E3 (slice analysis, bootstrap CIs). | H1, H2, H3, H4 | `data` |
| `decision` | Isotonic calibration, ECE and Brier. Cost-matrix threshold optimization under capacity K. Fixed-K review band. Batch-score every node and export the calibrated scores table. Run E4. | H5 | `models` |
| `agent` | Policy document (5–8 clauses). Four tools (risk score, neighborhood evidence, ring summary, policy lookup) with train-labels-only evidence. The agent with a structured output schema (decision, clause, evidence, confidence). The three agent variants (score-only, no-tools LLM, tool-grounded). Run E5: the τ sweep, Wilson CIs and the LLM-judge faithfulness audit. | H6 | `data`, `decision` |
| `deploy` | CDK (Python) stack: S3, DynamoDB, Lambdas wrapping the four tools, AgentCore Runtime (fallback: single Lambda), API Gateway and CloudWatch. `make deploy`, the demo recording, the README, the model card and the "how this scales" section. | Deliverables | `decision`, `agent` |

## Contracts between modules (each is defined in the provider's spec)

- `data → models`: `splits(seed)` returns train/val/test node indices. A feature matrix and typed relation edges.
- `data → agent`: `train_label_view()` returns labels with val/test masked as unknown.
- `models → decision`: per-node raw scores for val and test, per model and seed.
- `decision → agent`: scores table (node id, calibrated score, band flag) and the declared K and thresholds.
- `decision → deploy`: the same scores table, loaded into DynamoDB.
- `agent → deploy`: tool functions (pure Python, so Lambda handlers are thin wrappers), the output schema, and the policy document.

## Choices I made that you may want to change

1. **Calibration is in `decision`, not `models`.** `models` only produces raw scores. This keeps E1–E3 independent of E4.
2. **E5 lives in `agent`, not `deploy`.** The agent is evaluated locally and the endpoint is a wrapper. This matches the day 4 "valid JSON locally for 20 cases" gate, and the E5 numbers don't depend on AWS being up. The plan shows E5 running on day 5. I'm assuming it runs against the local agent, with the deployed endpoint smoke-tested separately.
3. **Batch scoring is part of `decision`.** It needs the calibrated scores and the band, so it can't come earlier.
4. **E6 (camouflage) is not a module.** It would be a stretch task in `models`, added only if time remains.
5. **The policy document sits in `agent`.** Its clauses are the agent's vocabulary. If you want it reviewed separately, I can split it out.

## Open questions

- Is the E5 plan in choice 2 right, or must E5 run through the deployed endpoint?
- Should the six baselines be one module, as proposed, or should GNNs get their own `gnn` module? I kept one module because the shared harness and E1 table are the main coupling.

## Next step

After you approve the map, I'll write one `spec/SPEC-<module>.md` per module, in build order, and stop for approval after each one.
