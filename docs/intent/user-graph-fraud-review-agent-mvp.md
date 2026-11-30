# Confirmed intent: user-graph-fraud-review-agent MVP

Source: `docs/project_description.md`, plus the open decisions settled in the interview.

- **Outcome:** A reproducible pipeline and deployed endpoint that scores Amazon fraud-graph users with a GNN, then lets a Sonnet 5.5 agent auto-resolve review-band cases at a calibrated confidence τ.
- **User:** The author, presenting a 10-minute interview walkthrough. The system's notional user is a fraud investigator.
- **Serves:** H1–H6, with the headline metric "automation rate at 99% precision".
- **Success:** E1–E5 tables and plots, a live endpoint, a demo recording, a model card and a README, all done by day 6.
- **Constraint:** 6 days. Science finishes by day 3, and the agent and AWS take days 4–5. If CARE-GNN or AWS slips, the fallbacks in the project description apply.

## Decisions settled in the interview

1. **Label visibility.** Agent tools see train labels only. Validation and test neighbors appear as unlabeled.
2. **E5 reporting.** Report automation–precision curves with Wilson CIs. τ is chosen on a validation sample that is disjoint from the test sample. State plainly that 99% is not statistically proven at n≈300.
3. **Review band.** E5 samples from the E4 band at one pre-declared K, using calibrated scores from the best model.
4. **Proposed model.** CARE-GNN, timeboxed to the first half of day 2. The fallback is relation-wise GraphSAGE with learned per-relation attention.
5. **Agent model and IaC.** Sonnet 5.5 runs all three agent variants (a Haiku 5.5 rerun is optional for cost comparison). Infrastructure is defined in CDK (Python). The model ID is kept in config.

## Assumed, not asked

- The cost matrix is a stated assumption (missed fraud ≈ 10× a wrongly blocked user), with sensitivity sweeps in E4.
- The faithfulness audit uses an LLM judge, since the hand-labeled gold set is deferred.

## Out of scope

Out-of-time validation, inductive real-time inference, VLM checks, investigator UI, drift monitoring, the human-labeled gold set, PC-GNN, and E6 unless time remains.
