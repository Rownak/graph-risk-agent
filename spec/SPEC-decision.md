# Spec: decision: V1 (sprint-1 contracts)
Status: approved

## Objective
Turn raw model scores into calibrated probabilities, assign each labeled node a band (clear, review, block), write the scores table the agent tools read, and apply the confidence gate that decides auto-resolve versus human review. V1 covers only what sprint 1 needs. Cost-based thresholds and E4 are deferred to sprint 3. It moves the headline metric (automation rate at 99% precision) by supplying the band and the gate.

## Validation protocol
Calibration quality (H5 groundwork, reported fully in E4). Baseline: uncalibrated XGBoost scores. Splits: seeds 0–4 from `SPEC-data`. The calibrator is fit on val only, and metrics are on test. Metrics: ECE (15 equal-width bins) and Brier, before and after calibration, as mean ± std over 5 seeds. Result artifact: `results/<dataset>/calib_xgb.json`. Falsification: if calibration does not lower ECE on test in a majority of seeds, report it as a finding and do not change the method to make it pass.

## Interfaces
- **From `models`:** `raw_scores(model, graph) -> ndarray` of shape (N,), the positive-class probability per node. Only labeled nodes are used.
- `fit_calibrator(score_val, y_val) -> IsotonicRegression` (`out_of_bounds="clip"`). Fit on val only.
- `ece(prob, y, n_bins=15) -> float` and `brier(prob, y) -> float`.
- `assign_band(score_cal, cfg) -> "clear" | "review" | "block"`:
  - `clear` if `s < review_low`
  - `review` if `review_low ≤ s < block_low`
  - `block` if `s ≥ block_low`
  - Provisional values in `configs/decision/default.yaml`: `review_low: 0.3`, `block_low: 0.8`, `tau: 0.9`.
- **Scores table** `artifacts/<dataset>/scores.csv`, one row per **labeled** node (Amazon: 8,639): `user_id, score_raw, score_cal, band, split, model_id`.
  - `split` ∈ {train, val, test}.
  - `model_id` is e.g. `xgb_seed0`.
  - The shape is a future DynamoDB item.
- `gate(output, tau) -> route`:
  - `auto` iff the output has no error and `confidence ≥ tau`
  - otherwise `human`
  - A review-band case never gets `rule`.
- **Out-of-band rule action:** `clear` gives `dismiss` and `block` gives `suspend`, both with `route = rule` and no LLM call.
- `batch_score` CLI: `uv run python -m user_graph_fraud_review_agent.decision.batch_score dataset=amazon`.

## Commands
- `uv run pytest tests/decision`
- `uv run python -m user_graph_fraud_review_agent.decision.batch_score dataset=amazon`
- Lint: `uv run ruff check .`

## Project structure
`src/user_graph_fraud_review_agent/decision/{calibrate,bands,batch_score,gate}.py`, `configs/decision/default.yaml`, `tests/decision/`.

## Code style
Google-style docstrings, type hints. Thresholds and τ come from config only.

```python
def gate(confidence: float, tau: float, error: str | None) -> str:
    """Returns "auto" only for an error-free output with confidence >= tau."""
    return "auto" if error is None and confidence >= tau else "human"
```

## Testing strategy
pytest. Calibration tests use synthetic scores with a known miscalibration. Gate tests cover just below τ, exactly τ, and an error case. A leakage test confirms the calibrator never sees train or test rows. The table test checks the schema and the row count against the labeled count.

## Boundaries
- Always: fit on val only. Treat the band edges and τ as provisional config, never as results.
- Ask first: changes to the table schema, the band semantics or τ's definition. Any new dependency.
- Never: tune τ or the band on the test split. Return `auto` for an invalid or errored output.

## Success criteria
- ECE and Brier are written for 5 seeds with before and after values and a git hash
- `scores.csv` has the exact columns, one row per labeled node, unique `user_id`, and no unlabeled node
- The gate returns `human` for confidence just below τ and `auto` at τ. An errored output is never `auto`
- Out-of-band users never reach the agent

## Out of scope (deferred)
- Cost-matrix thresholds, capacity K and E4: sprint 3
- Choosing τ by an E5 validation sweep: sprint 3 (τ = 0.9 is a placeholder)
- Calibrating the LLM's confidence: E5
- Loading the table into DynamoDB: sprint 4

## Open questions
1. Are the provisional band (0.3 ≤ s < 0.8) and τ = 0.9 acceptable as placeholders? (plan.md open question 3, still unanswered.)
2. Scores for train nodes are overfit (the model saw their labels). The table keeps them, flagged by `split`. `score-case` on a train-split user is allowed but its score is optimistic. Is that acceptable, or should `score-case` warn?
