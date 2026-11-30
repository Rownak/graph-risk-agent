# user-graph-fraud-review-agent

Fraud detection on a multi-relation user graph, with an LLM agent that resolves review-band cases and acts on its own only when a confidence gate allows it.

## Problem

Fraud rings look clean account by account, and investigators spend most of each case gathering evidence. This project asks two questions:

1. Does graph structure add signal beyond account features?
2. What share of review-band cases can be auto-resolved at 99% precision?

A model scores every user and the scores are calibrated. Users in a **review band** (too risky to ignore, not certain enough to block) go to an agent. The agent confirms fraud (`suspend`) or clears it (`dismiss`) and cites its evidence. A **confidence gate** applies the decision automatically only when confidence ≥ τ. Everything else goes to a human with the evidence attached.

The full problem statement, hypotheses (H1–H6) and experiments (E1–E6) are in [docs/project_description.md](docs/project_description.md).

## What is implemented today

Sprint 1 is complete: a local, end-to-end path with the simplest parts of each stage.

| Capability | Status |
|---|---|
| Config-driven `.mat` graph loader with stats verification (Amazon, YelpChi) | Done |
| Stratified 40/20/40 splits, seeds 0–4, saved and reloaded | Done |
| Train-labels-only view (no val/test labels visible to agent tools) | Done |
| Feature-only XGBoost, 5 seeds, results written with config and git hash | Done |
| Isotonic calibration (fit on validation only), ECE and Brier | Done |
| Scores table with review bands, one row per labeled node | Done |
| 1-tool agent (`risk_score`) on Amazon Bedrock, schema-validated output | Done |
| Confidence gate and `score-case` CLI | Done |
| GNN models, relation ablation, slice analysis (E1–E3) | Planned |
| 4-tool agent, policy document, cost-based thresholds (E4, E5) | Planned |
| AWS deployment | Planned |

## Architecture

```
 .mat graph ──► load_graph ──► splits (seeds 0-4) ──► XGBoost ──► isotonic calibration
 (config-driven)                                                          │
                                                                          ▼
                                                              scores table (CSV)
                                                       band: clear | review | block
                                                                          │
                          score-case <user_id> ◄──────────────────────────┘
                                   │
            ┌──────────────────────┴───────────────────────┐
       review band                                  clear / block band
            │                                               │
   agent (Bedrock, risk_score tool)              rule action, no LLM call
            │                                      dismiss / suspend
   schema validation (1 retry, else human)         route = rule
            │
   confidence gate: confidence ≥ τ ? auto : human
```

Modules mirror the capability map in [spec/capability-map.md](spec/capability-map.md): `data → models → decision → agent → deploy`. Datasets are selected by config (`dataset=amazon`, `dataset=yelpchi`), so code never hard-codes relation names or feature counts.

## Tech stack

- Python 3.11, [uv](https://docs.astral.sh/uv/), ruff, pytest
- numpy, scipy, scikit-learn, XGBoost
- Hydra / OmegaConf for YAML configs
- pydantic for the agent output schema
- boto3 and Amazon Bedrock (Converse API with tool use), Amazon Nova Micro as the agent model

Planned, not yet added: a GNN library (sprint 2), and AWS CDK, Lambda, DynamoDB and API Gateway (sprint 4).

## Quick start

Prerequisites: `uv`, `make`, the dataset file, and (for the agent step) AWS credentials with access to Amazon Nova Micro on Bedrock in `us-east-1`. The model ID and region are in [configs/agent/default.yaml](configs/agent/default.yaml). Credentials come from your environment or AWS profile and are never stored in the repo.

```bash
uv sync

# Place the CARE-GNN release file at data/raw/Amazon/Amazon.mat (git-ignored).
# YelpChi is optional: data/raw/YelpChi/YelpChi.mat

make train        # splits, XGBoost x5 seeds, calibration, scores table
make test         # pytest
make lint         # ruff
```

`make train` writes `results/amazon/e1_xgb.json` and `results/amazon/calib_xgb.json` (per-seed metrics, mean ± std, config, git hash) and `artifacts/amazon/scores.csv`.

### Usage

```bash
# Pick a review-band user from the scores table
awk -F, '$4=="review" && $5=="val" {print $1; exit}' artifacts/amazon/scores.csv

# Review band: the agent runs, then the gate sets the route (calls Bedrock)
uv run score-case 4125
```

```json
{
  "user_id": 4125,
  "decision": "dismiss",
  "clause": null,
  "evidence": [
    {
      "claim": "User has a moderate risk score of 0.4118 and falls into the review risk band.",
      "tool": "risk_score",
      "tool_output_ref": "risk_score:amazon:4125:xgb_seed0"
    }
  ],
  "confidence": 0.7,
  "route": "human",
  "model_id": "us.amazon.nova-micro-v1:0",
  "error": null
}
```

Here `route` is `human` because 0.7 is below τ = 0.9. Users in the clear or block band get `route: "rule"` with no LLM call. An unknown or unlabeled ID (Amazon nodes 0–3304) exits with code 2. Use `dataset=<name>` after the ID to select another dataset.

## Current results

Amazon, test split, mean ± std over seeds 0–4. These are the feature-only baseline only; no GNN has been run yet.

| Metric | Value |
|---|---|
| AUC-PR | 0.9228 ± 0.0052 |
| ROC-AUC | 0.9818 ± 0.0029 |
| Recall at 90% precision | 0.8316 ± 0.0174 |
| ECE, before → after isotonic | 0.0322 ± 0.0214 → 0.0076 ± 0.0018 |
| Brier, before → after isotonic | 0.0233 ± 0.0043 → 0.0200 ± 0.0016 |

Calibration is not better on every seed (seed 4 is marginally worse). A shuffled-label check gives chance-level AUC-PR, so the high score is not a leakage artifact.

## Roadmap

| Sprint | Outcome | Status |
|---|---|---|
| 1 | `score-case <id>` runs locally: XGBoost, calibration, 1-tool agent, confidence gate | **Complete** |
| 2 | The best GNN serves the same decision; main model comparison, relation ablation and slice analysis (E1–E3) | Planned |
| 3 | 4-tool agent with a policy document, cost-based thresholds, calibration and agent-automation experiments (E4, E5) | Planned |
| 4 | The same workflow behind a deployed AWS endpoint | Planned |
| 5 | Model card, results write-up and demo | Planned |

Details and acceptance criteria are in [tasks/plan.md](tasks/plan.md) and `tasks/sprint-N.md`. The Sprint 1 execution log is [dev_docs/execution_logs/sprint-1.md](dev_docs/execution_logs/sprint-1.md).

## Limitations and next steps

**Limitations**
- Only the feature-only XGBoost baseline exists. The hypotheses about GNNs and graph structure (H1–H4) are untested.
- The headline metric, automation rate at 99% precision, has not been measured. E5 has not been run.
- Nova Micro's self-reported confidence varied little (0.6–0.8) in a 20-case check, so no case cleared τ = 0.9 and none was auto-resolved. Whether it can drive the gate is an E5 question.
- The review band (0.3 ≤ score < 0.8) and τ = 0.9 are placeholders. The band holds only 128 of 8,639 labeled Amazon users (27 val, 49 test).
- The agent has one tool and no policy clause. Its evidence is the risk score only.
- Scores for train-split users are optimistic, because the model saw their labels. The `split` column flags them.
- The pipeline and CLI run on Amazon only. YelpChi is supported by the loader and verified, but not run end to end.
- The graphs have no timestamps, so out-of-time validation is not possible.
- Amazon nodes 0–3304 are unlabeled (CARE-GNN convention): they stay in the graph but are excluded from splits, training and scoring.

**Next steps**
- Sprint 2: add GNN baselines and run E1–E3 on the same splits and seeds.
- Sprint 3: add the remaining tools and policy document, choose the band and τ by experiment, and run E5.
- Sprint 4: deploy the workflow to AWS.
