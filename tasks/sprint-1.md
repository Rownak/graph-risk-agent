# Sprint 1 (MVP): run `score-case <user_id>` locally and get a JSON decision
Specs: `spec/capability-map.md` (modules `data`, `models`, `decision`, `agent`). `SPEC-data`, `SPEC-decision` and `SPEC-agent` are pending, so the interfaces below are provisional until those specs are approved.
Scope: dataset load and verification, 5-seed splits, train-label view, XGBoost (5 seeds), isotonic calibration, batch scores table, a 1-tool agent (risk score) on Bedrock, the confidence gate, the `score-case` CLI.
Deferred: GNNs and E1–E3 (sprint 2). Cost-based thresholds, the other 3 tools, the policy document, E4 and E5 (sprint 3). AWS (sprint 4).
End-to-end check: `make train && uv run score-case <band_user_id>` → JSON that validates against the agent output schema, with `route` = `auto` iff `confidence ≥ τ`. For an out-of-band user ID, the output has no LLM call and `route` = `rule`.

Every phase ends with pytest tests in `tests/`, a `dev_test/phase_1_N.py` script and an update to `dev_docs/execution_logs/sprint-1.md` (CLAUDE.md).

## Phase 1.1: Scaffold and the riskiest dependencies first
#### - [x] Task 1.1.1: Scaffold the uv project
**Description:** Create the Python 3.11 uv project with the `src/user_graph_fraud_review_agent` layout, ruff, pytest and a Makefile skeleton, so every later task has a home. The dependencies are approved in plan.md (including `hydra-core`). Pin Python 3.11 with `uv python install 3.11`. Add the Hydra root config `configs/config.yaml` with `dataset: amazon` in its defaults list.
**Acceptance criteria:**
- [x] `uv sync` succeeds, and `uv run ruff check .` and `uv run pytest` pass (one trivial import test)
- [x] `compose_config(overrides)` (Hydra compose API) returns the default config, and `dataset=yelpchi` switches the data group (one test)
- [x] The Makefile has `train`, `test` and `lint` targets (stubs are fine)
- [x] `artifacts/`, `.env` and credentials are git-ignored
**Verification:** `uv sync && uv run ruff check . && uv run pytest`
**Dependencies:** None (dependency approval)
**Files likely touched:** `pyproject.toml`, `Makefile`, `src/user_graph_fraud_review_agent/__init__.py`, `src/user_graph_fraud_review_agent/config.py`, `configs/config.yaml`, `tests/test_import.py`, `.gitignore`
**Size:** S

#### - [x] Task 1.1.2: Config-driven graph loader, verified on Amazon and YelpChi
**Description:** Implement `load_graph(cfg)` for the `.mat` format (scipy.io), driven by `configs/data/<name>.yaml` (see `spec/SPEC-data.md`). DGL is not used. It returns a library-neutral `Graph`. Add `amazon.yaml` and `yelpchi.yaml`. Keep `data/raw/` out of git. The pipeline in later tasks runs on Amazon only.
**Acceptance criteria:**
- [x] `load_graph(compose_config(["dataset=amazon"]).data)` returns a `Graph` with `x` (N×F), `y`, a `labeled` mask, and `relations` as `dict[name, (E,2) int64]` (both directions, as stored), with no scipy-sparse or DGL types. Relation names and feature count come from the config. A missing file raises a clear error
- [x] It logs N, labeled count, fraud rate among labeled nodes, and edges per relation, then checks them against the `expected` block of the config within tolerance. A mismatch raises
- [x] Amazon: N 11,944, F 25, 8,639 labeled (nodes 0–3304 unlabeled), fraud 9.50% of labeled, edges 351,216 / 7,132,958 / 2,073,474. YelpChi: N 45,954, F 32, all labeled, fraud 14.53%, edges 98,630 / 1,147,232 / 6,805,486. Both tests also check that the edge counts are twice the paper's Table 2
- [x] The execution log records the actual stats and the `.mat` keys used per dataset
**Verification:** `uv run pytest tests/data/test_load.py && uv run python -m dev_test.phase_1_1`
**Dependencies:** 1.1.1
**Files likely touched:** `src/user_graph_fraud_review_agent/data/load.py`, `configs/data/amazon.yaml`, `configs/data/yelpchi.yaml`, `tests/data/test_load.py`, `dev_test/phase_1_1.py`
**Size:** M

#### - [x] Task 1.1.3: Bedrock smoke call
**Description:** Make one live Converse call to the configured Amazon Nova Micro model with a trivial tool definition, to prove model access, the region and tool-use support on day 1.
**Acceptance criteria:**
- [x] `configs/agent/default.yaml` holds the model ID, region and `tau`. No credentials live in the repo
- [x] `bedrock_client.converse(...)` returns a tool-use block for a prompt that requires the tool
- [x] The live test is marked `@pytest.mark.live` and skipped by default. Unit tests use a stubbed client
**Verification:** `uv run pytest -m live tests/agent/test_bedrock_smoke.py`
**Dependencies:** 1.1.1
**Files likely touched:** `src/user_graph_fraud_review_agent/agent/bedrock.py`, `configs/agent/default.yaml`, `tests/agent/test_bedrock_smoke.py`
**Size:** S

#### - [x] Checkpoint 1.1
- [x] `uv run pytest` passes, and the live Bedrock test passed once (output in the execution log)
- [x] The dataset stats are verified and logged. The loader choice is recorded

## Phase 1.2: Split harness and label hygiene
#### - [x] Task 1.2.1: Stratified 40/20/40 splits for seeds 0–4
**Description:** Generate deterministic stratified splits per seed and persist them, so every model in every sprint uses identical indices.
**Acceptance criteria:**
- [x] `splits(seed)` returns disjoint train/val/test indices covering all labeled nodes (none of the unlabeled), with fraud rates within ±0.5 pp of each other
- [x] It is deterministic: two calls for the same seed match, and different seeds differ
- [x] The splits are saved to `artifacts/<dataset>/splits/seed_{k}.npz` and reloaded rather than regenerated
**Verification:** `uv run pytest tests/data/test_splits.py`
**Dependencies:** 1.1.2
**Files likely touched:** `src/user_graph_fraud_review_agent/data/splits.py`, `tests/data/test_splits.py`
**Size:** S

#### - [x] Task 1.2.2: Train-labels-only view
**Description:** Provide the label view the agent tools are allowed to see: the train label for train nodes, `unknown` for val and test nodes (confirmed decision).
**Acceptance criteria:**
- [x] `train_label_view(seed)` returns 1, 0 or −1 (unknown) per node
- [x] A test asserts that every val and test node is −1 and that every train node matches `y`
**Verification:** `uv run pytest tests/data/test_label_view.py`
**Dependencies:** 1.2.1
**Files likely touched:** `src/user_graph_fraud_review_agent/data/label_view.py`, `tests/data/test_label_view.py`
**Size:** XS

#### - [x] Task 1.2.3: Results writer
**Description:** A single writer for `results/<dataset>/<exp>.json` that stamps the config, git hash, seeds and timestamp, so nothing is ever hand-written (CLAUDE.md research rules).
**Acceptance criteria:**
- [x] `write_result(exp, metrics_per_seed, config)` writes the per-seed values plus mean ± std, the config and `git rev-parse HEAD`
- [x] It refuses to write if fewer than 5 seeds are present, unless `allow_partial=True`, which is recorded in the file
**Verification:** `uv run pytest tests/test_results.py`
**Dependencies:** 1.1.1
**Files likely touched:** `src/user_graph_fraud_review_agent/results.py`, `tests/test_results.py`
**Size:** S

#### - [x] Checkpoint 1.2
- [x] All tests pass, including phase 1.1's. `dev_test/phase_1_2.py` prints the split sizes and fraud rates per seed

## Phase 1.3: XGBoost score, calibration and scores table
#### - [x] Task 1.3.1: XGBoost on 5 seeds
**Description:** Train feature-only XGBoost per seed, using early stopping on validation only, and report the E1 tabular metrics. This is the first E1 row.
**Acceptance criteria:**
- [x] `results/<dataset>/e1_xgb.json` holds AUC-PR, ROC-AUC and recall at 90% precision on test, as mean ± std over seeds 0–4
- [x] A test confirms the training code never receives test indices before final evaluation (only val is passed to early stopping)
- [x] The seed-0 model is saved to `artifacts/<dataset>/models/xgb_seed0.json`
**Verification:** `uv run python -m user_graph_fraud_review_agent.models.xgb --seeds 0-4 && uv run pytest tests/models/test_xgb.py`
**Dependencies:** 1.2.1, 1.2.3
**Files likely touched:** `src/user_graph_fraud_review_agent/models/xgb.py`, `configs/model/xgb.yaml`, `tests/models/test_xgb.py`
**Size:** M

#### - [x] Task 1.3.2: Isotonic calibration on validation
**Description:** Fit isotonic regression on validation scores per seed. Report ECE and Brier before and after on test. Sprint 3's E4 reuses this code.
**Acceptance criteria:**
- [x] The calibrator is fit on val only, and the seed-0 calibrator is saved to `artifacts/<dataset>/models/xgb_seed0_iso.pkl`
- [x] `results/<dataset>/calib_xgb.json` holds ECE (15 bins) and Brier, before and after, as mean ± std over 5 seeds
**Verification:** `uv run pytest tests/decision/test_calibrate.py`
**Dependencies:** 1.3.1
**Files likely touched:** `src/user_graph_fraud_review_agent/decision/calibrate.py`, `tests/decision/test_calibrate.py`
**Size:** S

#### - [x] Task 1.3.3: Batch scores table
**Description:** Score every node with the seed-0 model and calibrator, and write the scores table that the tools, and later DynamoDB, read.
**Acceptance criteria:**
- [x] `artifacts/<dataset>/scores.csv` has columns `user_id, score_raw, score_cal, band, split, model_id`, one row per labeled node (Amazon: 8,639), where `band` ∈ {clear, review, block} from the provisional thresholds in `configs/decision/default.yaml`
- [x] The band counts are logged, and a test checks the schema and the row count
**Verification:** `uv run python -m user_graph_fraud_review_agent.decision.batch_score && uv run pytest tests/decision/test_batch_score.py`
**Dependencies:** 1.3.2
**Files likely touched:** `src/user_graph_fraud_review_agent/decision/batch_score.py`, `configs/decision/default.yaml`, `tests/decision/test_batch_score.py`
**Size:** S

#### - [x] Checkpoint 1.3
- [x] All tests pass. `results/<dataset>/e1_xgb.json` and `results/<dataset>/calib_xgb.json` exist with 5 seeds
- [x] Sanity check: XGBoost AUC-PR is in a plausible range for this dataset. If it looks too good, check for leakage before moving on

## Phase 1.4: 1-tool agent, gate and CLI
#### - [x] Task 1.4.1: Agent output schema
**Description:** Define the decision schema shared by the CLI, E5 and the endpoint. It is provisional until `SPEC-agent` is approved.
**Acceptance criteria:**
- [x] The pydantic model has `user_id`, `decision` ∈ {suspend, dismiss}, `clause` (nullable in sprint 1), `evidence` (list of `{claim, tool, tool_output_ref}`), `confidence` ∈ [0, 1], `route` ∈ {auto, human, rule}, `model_id` and `error` (nullable)
- [x] Tests reject an out-of-range confidence, an unknown decision, and evidence without a tool reference
**Verification:** `uv run pytest tests/agent/test_schema.py`
**Dependencies:** 1.1.1
**Files likely touched:** `src/user_graph_fraud_review_agent/agent/schema.py`, `tests/agent/test_schema.py`
**Size:** S

#### - [x] Task 1.4.2: `risk_score` tool
**Description:** A pure function that looks up a user's calibrated score, band and model ID in the scores table, and returns a JSON-serializable dict with a stable `tool_output_ref`.
**Acceptance criteria:**
- [x] It returns `{user_id, score_cal, band, model_id, ref}` for a known ID, and a structured error for an unknown one
- [x] It exposes its Bedrock tool spec (name, description, input schema)
**Verification:** `uv run pytest tests/agent/test_tools.py`
**Dependencies:** 1.3.3
**Files likely touched:** `src/user_graph_fraud_review_agent/agent/tools.py`, `tests/agent/test_tools.py`
**Size:** XS

#### - [x] Task 1.4.3: Agent loop with one tool
**Description:** Converse tool-use loop: send the case, run the tool calls, and parse the final answer into the schema. On an invalid answer, retry once. If it is still invalid, return `route = human` with `error` set.
**Acceptance criteria:**
- [x] With a stubbed Bedrock client, it returns a schema-valid decision. It handles a tool call, then a final answer
- [x] With a stub that returns invalid JSON twice, it returns `route = human` with `error` set, never `auto`
- [x] Every `evidence[].tool_output_ref` matches a ref the tool actually returned in that run
**Verification:** `uv run pytest tests/agent/test_loop.py`
**Dependencies:** 1.1.3, 1.4.1, 1.4.2
**Files likely touched:** `src/user_graph_fraud_review_agent/agent/loop.py`, `src/user_graph_fraud_review_agent/agent/prompts.py`, `tests/agent/test_loop.py`
**Size:** M

#### - [x] Task 1.4.4: Confidence gate and `score-case` CLI
**Description:** The CLI entry point. For a review-band user, it runs the agent and applies the gate (`auto` if `confidence ≥ τ`, otherwise `human`). For an out-of-band user, it returns the band's rule action with `route = rule` and no LLM call. It prints JSON.
**Acceptance criteria:**
- [x] `uv run score-case <id>` prints one JSON object that validates against the schema. The exit code is nonzero for an unknown ID
- [x] Gate tests: confidence just below τ gives `human`, at τ gives `auto`, and an out-of-band user never calls the agent stub
**Verification:** `uv run pytest tests/decision/test_gate.py tests/test_cli.py`
**Dependencies:** 1.4.3
**Files likely touched:** `src/user_graph_fraud_review_agent/decision/gate.py`, `src/user_graph_fraud_review_agent/cli.py`, `pyproject.toml` (script entry), `tests/decision/test_gate.py`, `tests/test_cli.py`
**Size:** S

#### - [x] Checkpoint 1.4
- [x] All tests pass. One live `score-case` run on a review-band user returns valid JSON (output in the execution log)

## Phase 1.5: End-to-end wiring
#### - [x] Task 1.5.1: `make train` pipeline target
**Description:** Wire the load, splits, XGBoost (5 seeds), calibration and batch-scoring steps into `make train`, so the sprint-1 end-to-end command works from a clean `artifacts/`.
**Acceptance criteria:**
- [x] `rm -rf artifacts && make train` regenerates the splits, models, `scores.csv` and both results files
- [x] A rerun reproduces the same metrics (fixed seeds)
**Verification:** `make train` run twice, then diff the two `results/<dataset>/e1_xgb.json` metric blocks
**Dependencies:** 1.3.3
**Files likely touched:** `Makefile`, `dev_test/phase_1_5.py`
**Size:** XS

#### - [x] Task 1.5.2: 20-case local run
**Description:** Run `score-case` live on 20 review-band users, chosen with a fixed sample seed from the val split so test cases stay unused for E5. Record the share of valid JSON and the auto/human split. This is the day-4 "valid JSON for 20 cases" gate, brought forward. It's an operational check, not a reported result.
**Acceptance criteria:**
- [x] 20 of 20 outputs validate against the schema, or every failure is routed to `human` with `error` set
- [x] The counts, p50 latency and approximate cost are written to the execution log
**Verification:** `uv run python -m dev_test.phase_1_5 --n 20`
**Dependencies:** 1.4.4, 1.5.1
**Files likely touched:** `dev_test/phase_1_5.py`, `dev_docs/execution_logs/sprint-1.md`
**Size:** S

#### - [x] Checkpoint 1.5
- [x] All tests pass. The end-to-end check above passes from a clean `artifacts/`

## Sprint 1 gate
- [ ] `make train && uv run score-case <band_user_id>` returns schema-valid JSON with the correct `route`, and an out-of-band ID returns `route = rule`
- [ ] Regression check: none, since this is the first sprint. `uv run pytest` passes in full
- [ ] All task acceptance criteria above are met. `results/<dataset>/e1_xgb.json` and `results/<dataset>/calib_xgb.json` have 5 seeds and a git hash
- [ ] The execution log is complete. The sprint-1 status is set to done in `tasks/plan.md`
- [ ] Human reviewed before sprint 2 starts
