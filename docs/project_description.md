# user-graph-fraud-review-agent — MVP Project Description

## Overview

user-graph-fraud-review-agent flags suspicious user accounts with a GNN, then uses an LLM agent to resolve the flagged cases an investigator would normally work. A **case** is one account whose risk score falls in the review band: too risky to ignore, not certain enough to block automatically. The agent either **confirms fraud** (suspend the account) or **clears it** (dismiss the alert), citing its evidence. The decision is applied without a human only when the agent's calibrated confidence clears a threshold set for 99% precision. Every other case goes to an investigator with the evidence already gathered.

**Example (illustrative).** Account U-4821 scores 0.62, inside the review band. The agent calls its tools and finds:

- 14 of the account's 18 same-product neighbors are known fraud.
- It belongs to a 23-account cluster that gave the same 6 products 5 stars in the same week.
- That pattern matches policy clause P3, coordinated review manipulation.

It returns `{decision: suspend, clause: P3, evidence: […], confidence: 0.97}`. Because 0.97 ≥ τ, the account is suspended automatically. A second account at 0.58 with mixed neighbors and no ring returns confidence 0.71, so it goes to the review queue with the agent's evidence attached.

The business problem: fraud rings look clean account by account, and investigators spend most of each case gathering evidence. The MVP measures two things: whether graph structure adds signal beyond account features, and what share of review-band cases can be auto-resolved at 99% precision.

## Problem formulation

The system solves three linked problems: node risk estimation, an action policy under review capacity, and selective automation.

1. **Risk estimation.** Given a heterogeneous graph G = (V, {E\_r}) with users V, relations r ∈ {U-P-U, U-S-U, U-V-U}, node features x\_v and labels y\_v ∈ {0, 1}, estimate s\_v = P(y\_v = 1 | x, G). This is semi-supervised node classification with class imbalance and heterophily (fraudsters deliberately link to legitimate users).
2. **Action policy.** Map calibrated scores to actions {clear, review, block}. Choose thresholds that maximize expected net value under a cost matrix, subject to at most K cases per day entering review.
3. **Selective automation.** For each flagged case the agent returns (decision, cited evidence, policy clause, confidence c). A case is auto-resolved when c ≥ τ, otherwise it goes to a human. Pick τ to maximize automation rate subject to precision ≥ 99% on auto-resolved cases.

```latex
\max_{t_r < t_b} \; \sum_{v} \mathbb{E}\left[\text{value}(a_v(t_r, t_b), y_v)\right] \quad \text{s.t.} \quad \left|\{v : t_r \le s_v < t_b\}\right| \le K
```

Here t\_r and t\_b are the review and block thresholds. Costs per error type (missed fraud, wrongly blocked user, review minutes) are stated assumptions, and results are reported across a range of them.

## Hypotheses

Each hypothesis is falsifiable and maps to one experiment. A negative result is reported as a finding, not hidden.

| ID | Hypothesis | Tested by | Falsified if |
| --- | --- | --- | --- |
| H1 | A relation-aware, heterophily-robust GNN beats a feature-only XGBoost on AUC-PR | E1 | Gain < 1 std across 5 seeds |
| H2 | Signal is concentrated in one relation; merging all relations hurts a vanilla GCN | E2 | Single-relation and merged-graph results are equal |
| H3 | XGBoost plus neighbor-aggregate features closes most of the GNN gap | E1 | The hybrid recovers < 50% of the gap |
| H4 | GNN gains are largest on low-homophily and low-degree nodes | E3 | Gains are uniform across slices |
| H5 | Calibrated, capacity-constrained thresholds beat a fixed 0.5 cutoff on net value | E4 | No gain at any tested K |
| H6 | A tool-grounded agent with abstention automates more cases at 99% precision than score-only routing, with fewer unsupported claims than a no-tools LLM | E5 | Automation rate is no higher, or unsupported claims are not lower |

H3 is the honest-scientist hypothesis: on this dataset, strong features may carry most of the signal, and showing when a GNN earns its cost is a stronger result than a leaderboard number.

## Data and baselines

The primary dataset is the Amazon user fraud graph from the CARE-GNN paper (Dou et al., CIKM 2020), loaded through DGL's `FraudAmazonDataset`. From memory it has about 11.9K users, 25 handcrafted features, about 9.5% fraud labels, and three relations: same product reviewed, same star rating in the same week, and similar review text. Verify these figures on load.

**Split:** stratified 40/20/40 train/validation/test, 5 seeds, reported as mean ± std. The DGL version has no timestamps, so out-of-time validation is not possible here. This is a stated limitation.

| Baseline | Type | What it isolates |
| --- | --- | --- |
| Logistic regression | Features only | Floor |
| XGBoost | Features only | Strong tabular reference |
| XGBoost + graph features | Hybrid | Whether simple neighbor aggregates are enough (H3) |
| GCN on merged graph | Homogeneous GNN | Cost of ignoring relation types and heterophily (H2) |
| GraphSAGE (per relation, concatenated) | Relation-aware GNN | Benefit of separating relations |
| CARE-GNN or PC-GNN | Heterophily-aware GNN | Proposed model (H1) |

Agent baselines for H6: (a) score-only routing with no LLM, (b) an LLM given raw features with no tools, (c) the full tool-grounded agent.

## Experiments

E1 to E5 are core and E6 is a stretch goal. Every experiment uses the same splits and seeds.

1. **E1, main comparison (H1, H3).** All six baselines, with AUC-PR, ROC-AUC and recall at 90% precision. Hyperparameters are tuned on validation only, with a fixed budget per model so the comparison is fair.
2. **E2, relation ablation (H2).** The best GNN on each single relation, each pair, and all three. Report per-relation label homophily (the share of edges joining same-label nodes) next to the results to explain them.
3. **E3, slice analysis (H4).** Test nodes bucketed by degree and by local homophily. Report the GNN minus XGBoost gain per bucket, with bootstrap 95% confidence intervals.
4. **E4, calibration and decision policy (H5).** ECE and Brier score before and after isotonic calibration. Sweep review capacity K and cost ratios, and plot net value for the optimized thresholds against a fixed 0.5 cutoff.
5. **E5, agent automation (H6).** Sample about 300 test cases across score bands and run agents (a) to (c). Sweep τ to trace the automation–precision curve, and audit every claim for a matching tool output.
6. **E6, camouflage robustness (stretch).** Inject edges from fraud nodes to random benign nodes at 5–20% of fraud degree, then measure how much AUC-PR falls for XGBoost + graph features versus the GNN.

## Evaluation metrics

The headline metric is the automation rate at 99% precision on auto-resolved cases. AUC-PR is the primary model metric because only about 9.5% of labels are fraud.

| Layer | Metric | Why it matters |
| --- | --- | --- |
| Model | AUC-PR (primary), ROC-AUC | AUC-PR handles imbalance; ROC-AUC allows comparison with published results |
| Model | Recall at 90% precision | Fraud caught at an operating point investigators would accept |
| Calibration | ECE, Brier score | Thresholds and abstention depend on trustworthy probabilities |
| Decision | Net value at review capacity K | Converts model quality into business terms |
| Decision | False-block rate on legitimate users | Customer friction and selling-partner trust |
| Agent | Automation rate at 99% precision | Share of the queue removed from humans safely |
| Agent | Evidence faithfulness (% of claims traced to a tool output) | Guards against hallucinated evidence |
| Agent | Abstention rate, p50/p95 latency, cost per case | Operational feasibility |
| Business | Estimated investigator hours saved | Auto-resolved cases × assumed minutes per case, stated as an assumption |

## System architecture and minimal AWS deployment

GNN scoring runs offline as a batch job. The online path is one API call: the agent gathers evidence through tools and a confidence gate decides whether a human sees the case.

&#91;embedded content: user-graph-fraud-review-agent architecture · offline scoring, online agent, confidence gate\]

The deployment shows the system working end to end and stays small on purpose: S3 for data and artifacts, DynamoDB for scores and the case log, Lambda for the four tools, Bedrock AgentCore Runtime and a Bedrock model for the agent, API Gateway for the endpoint, and CloudWatch for latency and decision logs. Infrastructure is defined in AWS CDK or SAM so `make deploy` rebuilds it, and the whole stack stays near zero cost when idle.

## MVP scope, deliverables and deferred features

The MVP is one dataset, one proposed GNN, one agent, and one deployed endpoint. Everything else is deferred and explained in the interview as a planned extension.

**In scope**

- Offline training and evaluation of the six baselines (E1–E5)
- Batch scoring of every node, with scores stored for online lookup
- An agent with four tools: risk score, neighborhood evidence, ring summary, policy lookup
- A policy document of 5–8 clauses written for the project
- One AWS endpoint that takes a user ID and returns a structured decision

**Deliverables**

- [ ] GitHub repo with a reproducible pipeline (`make train`, `make eval`, `make deploy`)
- [ ] Results tables for E1–E5, with plots: PR curves, net value vs. K, automation vs. precision
- [ ] A model card covering intended use, limitations and slice results
- [ ] A deployed endpoint and a 2-minute demo recording
- [ ] A README with the architecture diagram and a "how this scales" section
- [ ] A 10-minute interview walkthrough: problem, hypotheses, results, trade-offs

**Deferred**

| Feature | Why deferred | How it would plug in |
| --- | --- | --- |
| Out-of-time validation | No timestamps in the dataset | Repeat E1 on Elliptic++, which has 49 time steps |
| Real-time inductive GNN inference | Transductive batch scoring is enough for a demo | GraphSAGE with neighbor sampling behind an endpoint, plus a feature store |
| VLM listing checks | Different modality, no time | One more agent tool, called only on listing cases |
| Investigator UI and feedback loop | Ops tooling, not science | Log overrides as labels for retraining and for recalibrating τ |
| Drift monitoring and retraining | Needs a time stream | PSI on features and scores; retrain when PSI exceeds 0.2 |
| Human-labeled agent gold set | Labeling time | 100 cases labeled by hand to validate the LLM judge |

## 6-day plan and risks

The science is done by the end of day 3. Days 4–5 build the agent and deployment, and day 6 is for the write-up and rehearsal.

| Day | Work | Done when |
| --- | --- | --- |
| 1 | Load the data, write the split and seed harness, run LR, XGBoost and XGBoost + graph features | E1 tabular rows filled for 5 seeds |
| 2 | GCN, GraphSAGE and CARE-GNN or PC-GNN; relation ablation | E1 and E2 tables complete |
| 3 | Slice analysis, calibration, threshold optimization; batch-score all nodes and export to S3 | E3 and E4 plots saved; scores in S3 |
| 4 | Write the policy doc; build the tools as Lambdas; build the agent and its output schema | Agent returns valid JSON locally for 20 cases |
| 5 | Deploy to AWS; run E5 on about 300 cases; faithfulness audit | Endpoint live; automation–precision curve plotted |
| 6 | README, model card, demo recording, rehearsal | Walkthrough fits in 10 minutes |

**Risks and fallbacks**

- CARE-GNN or PC-GNN code doesn't run on current PyG/DGL → use a relation-wise GraphSAGE with a learned per-relation attention, and say so.
- The GNN doesn't beat XGBoost → lead with H3 and the slice results; this is a credible finding.
- AWS setup slips on day 5 → drop AgentCore and run the agent inside one Lambda behind API Gateway.
- E5 shows few cases clear 99% precision → report the full curve and the operating point that does work; the tradeoff itself is the result.
