# Sprint 1 execution log

## Phase 1.1: Scaffold and riskiest dependencies

### Implemented
- **1.1.1 Scaffold:** uv project (Python 3.11.15 via `uv python install 3.11`), `src/user_graph_fraud_review_agent`, ruff (Google docstrings enforced in `src/`), pytest (`live` marker skipped by default), Makefile (`train` stub, `test`, `lint`), Hydra root config `configs/config.yaml`, `compose_config()` in `config.py`.
- **1.1.2 Loader:** `load_graph(cfg)` reads a `.mat` file from the dataset YAML, returns a numpy-only `Graph`, and raises if any stat differs from the config's `expected` block. Loader used: `scipy.io.loadmat` (no DGL).
- **1.1.3 Bedrock smoke:** `agent/bedrock.py` (`make_client`, `converse`, `tool_use_blocks`) and `configs/agent/default.yaml`. One live Converse call to `us.amazon.nova-micro-v1:0` in `us-east-1` returned a tool-use block.

### Dataset stats (actual values, logged on load)
| | Amazon | YelpChi |
|---|---|---|
| N / F | 11,944 / 25 | 45,954 / 32 |
| Labeled | 8,639 (nodes 0-3304 unlabeled) | 45,954 |
| Fraud rate (labeled) | 9.50% | 14.53% |
| Edges (both directions) | upu 351,216; usu 7,132,958; uvu 2,073,474 | rur 98,630; rtr 1,147,232; rsr 6,805,486 |
| `.mat` keys | features, label, net_upu, net_usu, net_uvu | features, label, net_rur, net_rtr, net_rsr |

Edge counts are exactly 2x the CARE-GNN paper's Table 2. Relations are symmetric with no self-loops (tested).

### Decisions and deviations
- Config field is `mat_keys`, not `keys`: `DictConfig.keys()` shadows an attribute named `keys`. `SPEC-data` updated.
- `dataset=<name>` is mapped by `compose_config` to the Hydra `data` group (`data=<name>`), because a defaults-list interpolation on `${dataset}` failed to resolve.
- `.gitignore`: the existing bare `data/` pattern would have ignored `src/user_graph_fraud_review_agent/data/`, `configs/data/` and `tests/data/`. Anchored it to `/data/`.
- `make` is not installed on this Windows machine, so the Makefile targets were not run. The underlying `uv run` commands were run directly.
- Region (`us-east-1`) comes from the existing AWS config and no profile is set. Both are defaults in `configs/agent/default.yaml`.

### Files
Created: `pyproject.toml`, `.python-version`, `Makefile`, `uv.lock`, `configs/config.yaml`, `configs/data/{amazon,yelpchi}.yaml`, `configs/agent/default.yaml`, `src/user_graph_fraud_review_agent/{__init__,config}.py`, `src/user_graph_fraud_review_agent/data/{__init__,graph,load}.py`, `src/user_graph_fraud_review_agent/agent/{__init__,bedrock}.py`, `tests/test_import.py`, `tests/data/test_load.py`, `tests/agent/test_bedrock_smoke.py`, `dev_test/{__init__,phase_1_1}.py`. Modified: `.gitignore`, specs and task files (status, wording).

### Tests and commands
- `uv sync && uv run ruff check . && uv run pytest` -> 9 passed, 1 deselected (live)
- `uv run pytest -m live tests/agent/test_bedrock_smoke.py` -> 1 passed (live Nova Micro call, tool-use block returned)
- `uv run python -m dev_test.phase_1_1` -> prints the stats above for both datasets

### Results
None yet (no `results/*.json` until phase 1.3).

## Phase 1.2: Split harness and label hygiene

### Implemented
- **1.2.1 Splits:** `make_splits(graph, seed, ratios)` shuffles each class with `default_rng(seed)` and cuts 40/20/40 over **labeled nodes only**. `get_splits(graph, seed, cfg.split)` saves to `artifacts/<dataset>/splits/seed_{k}.npz` and reloads rather than regenerating. A saved file whose size does not match the graph's labeled count raises. Ratios and seeds live in `configs/split/default.yaml` (added to the root defaults list).
- **1.2.2 Label view:** `train_label_view(graph, split)` returns 1/0 for train nodes and -1 for val, test and unlabeled nodes.
- **1.2.3 Results writer:** `write_result(exp, dataset, metrics_per_seed, config, allow_partial=False)` writes `results/<dataset>/<exp>.json` with per-seed values, mean and sample std (ddof=1), config, git hash, seeds and timestamp. It refuses fewer than 5 seeds unless `allow_partial=True` (recorded in the file) and refuses seeds with differing metric names.

### Decisions and assumptions
- Std is the sample std (ddof=1). Say if you prefer the population std.
- `git_hash` is `HEAD` only. It does not flag uncommitted changes, so a result made on a dirty tree carries the last commit's hash.
- Spec names (`make_splits`, `get_splits`) differ from the task text's `splits(seed)`, following SPEC-data.
- Split and label-view tests run on a synthetic graph (different relation names, 100 unlabeled nodes) plus one real-Amazon check across seeds 0-4.

### Results (Amazon, seeds 0-4; sizes identical across seeds)
train 3,455 / val 1,728 / test 3,456. Fraud rate train 9.49% / val 9.49% / test 9.52%. Train-label view exposes 3,455 labels.

### Files
Created: `src/user_graph_fraud_review_agent/data/{splits,label_view}.py`, `src/user_graph_fraud_review_agent/results.py`, `configs/split/default.yaml`, `tests/data/{conftest,test_splits,test_label_view}.py`, `tests/test_results.py`, `dev_test/phase_1_2.py`. Modified: `configs/config.yaml`.

### Tests and commands
- `uv run ruff check . && uv run pytest` -> 20 passed, 1 deselected (live); includes phase 1.1's tests
- `uv run python -m dev_test.phase_1_2` -> prints sizes and fraud rates above
- `make lint test`: passes (run later, once `make` was installed; see Phase 1.5)

## Phase 1.3: XGBoost score, calibration and scores table

### Implemented
- **1.3.1 XGBoost:** `models/xgb.py` trains feature-only XGBoost per seed with early stopping on val only (`train_xgb` has no test parameter). Test is used only after training, for AUC-PR, ROC-AUC and recall at 90% precision. All five models are saved to `artifacts/amazon/models/xgb_seed{k}.json` (the task asks for seed 0; the others are needed by calibration). Fixed hyperparameters in `configs/model/xgb.yaml`, no tuning in sprint 1.
- **1.3.2 Calibration:** `decision/calibrate.py` fits isotonic regression on val only (clipped to [0, 1]) and reports ECE (15 equal-width bins) and Brier before and after on test. The seed-0 calibrator is saved to `artifacts/amazon/models/xgb_seed0_iso.pkl`.
- **1.3.3 Scores table:** `decision/{bands,batch_score}.py` write `artifacts/amazon/scores.csv` with columns `user_id, score_raw, score_cal, band, split, model_id`, one row per labeled node (8,639). Bands use `configs/decision/default.yaml` (0.3 / 0.8, provisional).

### Results (Amazon, test split, mean ± std over seeds 0-4; sample std)
| File | Metric | Value |
|---|---|---|
| `results/amazon/e1_xgb.json` | AUC-PR | 0.9228 ± 0.0052 |
| | ROC-AUC | 0.9818 ± 0.0029 |
| | Recall at 90% precision | 0.8316 ± 0.0174 |
| `results/amazon/calib_xgb.json` | ECE before → after | 0.0322 ± 0.0214 → 0.0076 ± 0.0018 |
| | Brier before → after | 0.0233 ± 0.0043 → 0.0200 ± 0.0016 |

Calibration is not uniformly better: for seed 4 both ECE (0.0088 → 0.0089) and Brier (0.0207 → 0.0221) are slightly worse after calibration. Reported as is.

Scores table (seed-0 model): clear 7,857, review 128, block 654. Review by split: train 52, val 27, test 49.

### Sanity check on the high AUC-PR (checkpoint 1.3 asks for a leakage check)
0.92 AUC-PR is high next to CARE-GNN's ~0.89 AUC, but that paper's own result says features alone carry most of the signal on Amazon (§4.3). Checks run on seed 0 (throwaway script, not in the repo):
- Training on shuffled labels gives AUC-PR 0.094 and ROC-AUC 0.489 on test, i.e. chance (fraud rate is 9.5%), so the pipeline does not leak labels through the split or features.
- The best single feature has |corr| 0.654 with the label, so one strong feature explains a lot.
- 91 of 3,456 test rows (2.6%) have an exact feature duplicate in train. This is a property of the data, not a split bug, and it gives a small optimistic bias.

### Assumptions and issues for review
- `tau` stays in `configs/agent/default.yaml` (task 1.1.3 puts it there). `SPEC-decision` listed it in the decision config. I did not duplicate it.
- **The review band is thin:** 0.3 ≤ s < 0.8 holds only 49 test cases. E5's planned ~300 cases cannot be drawn from it, and task 1.5.2 needs 20 review cases from val (27 available). Sprint 3's band choice needs to account for this.
- Train rows in the table have optimistic scores (the model saw their labels); the `split` column flags them.
- `models/xgb.py` accepts `--seeds` plus Hydra overrides (`dataset=...`).

### Files
Created: `src/user_graph_fraud_review_agent/models/{__init__,xgb}.py`, `src/user_graph_fraud_review_agent/decision/{__init__,calibrate,bands,batch_score}.py`, `configs/model/xgb.yaml`, `configs/decision/default.yaml`, `tests/models/test_xgb.py`, `tests/decision/{test_calibrate,test_batch_score}.py`, `dev_test/phase_1_3.py`. Modified: `configs/config.yaml` (model, decision and agent groups), `src/user_graph_fraud_review_agent/config.py` (`artifact_dir`), `tests/conftest.py` (moved from `tests/data/`).

### Tests and commands
- `uv run ruff check . && uv run pytest` -> 32 passed, 1 deselected (live)
- `uv run python -m user_graph_fraud_review_agent.models.xgb --seeds 0-4`
- `uv run python -m user_graph_fraud_review_agent.decision.calibrate`
- `uv run python -m user_graph_fraud_review_agent.decision.batch_score`
- `uv run python -m dev_test.phase_1_3`

## Phase 1.4: 1-tool agent, gate and CLI

### Implemented
- **1.4.1 Schema** (`agent/schema.py`): `AgentOutput` (+ `Evidence`) and `LLMAnswer` (what the model must return). Rejects out-of-range confidence, unknown decision and evidence without a tool ref.
- **1.4.2 Tool** (`agent/tools.py`): `risk_score(user_id, table, dataset)` returns `{user_id, score_cal, band, model_id, ref}` with `ref = risk_score:<dataset>:<user_id>:<model_id>`, or `{"error": "unknown_user"}`; `RISK_SCORE_SPEC` is the Bedrock tool spec; `load_scores` reads the scores table.
- **1.4.3 Loop** (`agent/loop.py`, `agent/prompts.py`): Converse tool-use loop (max 6 turns). The final answer must parse as JSON, validate against `LLMAnswer`, and cite only refs the tool returned in the same run. One retry on an invalid answer, then `route = human` with `error`. A Bedrock exception also gives `human` with `error`.
- **1.4.4 Gate and CLI** (`decision/gate.py`, `cli.py`): `gate` returns `auto` only for an error-free output with `confidence >= tau`. Review-band users go through the agent and the gate. Clear and block users get `dismiss` / `suspend` with `route = rule` and no LLM call. `uv run score-case <id> [overrides]` prints one JSON object; exit code 2 for an unknown or unlabeled ID.

### Decisions and spec changes (approved where noted)
- **`decision` is nullable only when `error` is set** (approved by you). A validator also rejects `route = auto` when `error` is set. `SPEC-agent` updated.
- A valid LLM answer must cite at least one evidence item (stricter than the spec's "refs must match"; an auto-resolved case with no evidence should not exist). `SPEC-agent` updated.
- `run_agent` returns `route = human` as a placeholder. The gate sets the final route.
- Rule outputs use `confidence` = the calibrated probability that the rule action is right (`1 - score` for clear, `score` for block), and `model_id = rule:xgb_seed0`.
- The agent config gained `max_turns` and per-dataset `dataset_context` prompt text (no dataset wording in code).
- `clause` is always null (no policy document until sprint 3).

### Live checkpoint run (Nova Micro, us-east-1)
- `score-case 4125` (review band, calibrated score 0.4118, val split): valid JSON, `decision = dismiss`, `confidence = 0.7`, evidence ref `risk_score:amazon:4125:xgb_seed0`, `route = human` (0.7 < tau 0.9).
- `score-case 3305` (clear band): `route = rule`, `dismiss`, no LLM call.
- `score-case 10` (unlabeled node): message on stderr, exit code 2.
Only one live review case was run here. The 20-case run and its valid-JSON rate are task 1.5.2.

### Files
Created: `src/user_graph_fraud_review_agent/agent/{schema,tools,prompts,loop}.py`, `src/user_graph_fraud_review_agent/decision/gate.py`, `src/user_graph_fraud_review_agent/cli.py`, `tests/agent/{test_schema,test_tools,test_loop}.py`, `tests/decision/test_gate.py`, `tests/test_cli.py`, `dev_test/phase_1_4.py`. Modified: `configs/agent/default.yaml`, `pyproject.toml` (script entry), `spec/SPEC-agent.md`.

### Tests and commands
- `uv run ruff check . && uv run pytest` -> 62 passed, 1 deselected (live)
- `uv run score-case <review_user_id>` (live), `uv run python -m dev_test.phase_1_4`

## Phase 1.5: End-to-end wiring

### Implemented
- **1.5.1 `make train`:** the Makefile target runs XGBoost (seeds 0-4, creates the splits on first use), calibration and batch scoring for `DATASET` (default `amazon`).
- **1.5.2 20-case run:** `dev_test/phase_1_5.py --n 20` samples 20 review-band users from the **val** split (`default_rng(0)`, so test cases stay unused for E5) and runs them live through Nova Micro and the gate.

### Verification
- First verified by running the three recipe commands directly (twice, from a deleted `artifacts/`), because `make` was not yet on PATH. After `make` was installed, `rm -rf artifacts && make train` was run and exited 0 with the same metrics and band counts; `make lint test` also passes.
- Both runs regenerated the splits, models, `scores.csv` (8,639 rows; clear 7,857 / review 128 / block 654) and both results files. The per-seed metrics and summaries in `results/amazon/e1_xgb.json` and `calib_xgb.json` are identical between the two runs (compared programmatically) and identical to the Phase 1.3 values. Only `git_hash`, `timestamp` and the stored config differ (the config gained the agent group, `max_turns` and `dataset_context`).

### 20-case live run (operational check, not a reported result)
| | |
|---|---|
| Valid outputs | 20 / 20 (`error` null) |
| Routes | auto 0, human 20 |
| Decisions | dismiss 17, suspend 3 |
| Self-reported confidence | 0.6 (x12), 0.7 (x7), 0.8 (x1) |
| p50 latency per case | 1.87 s |
| Tokens in / out | 30,008 / 6,947 |
| Approx cost | $0.002 for 20 cases (Nova Micro list price $0.035 / $0.14 per 1M tokens, from memory; verify) |

**Finding:** with tau = 0.9, no case was auto-resolved. Nova Micro's confidence barely varies (0.6-0.8), so it carries little information for the gate. E5 (sprint 3) measures this; it is a risk for H6 and relevant to the choice of agent model or confidence method. I did not tune the prompt or tau to change it. The agent's decisions were not compared with the val labels in this run.

### Tests and commands
- `uv run ruff check . && uv run pytest` -> 62 passed, 1 deselected (live)
- `uv run python -m dev_test.phase_1_5 --n 20` (live Bedrock)
