# Sprint 1 execution log

## Phase 1.1: Scaffold and riskiest dependencies

### Implemented
- **1.1.1 Scaffold:** uv project (Python 3.11.15 via `uv python install 3.11`), `src/graph_risk_agent`, ruff (Google docstrings enforced in `src/`), pytest (`live` marker skipped by default), Makefile (`train` stub, `test`, `lint`), Hydra root config `configs/config.yaml`, `compose_config()` in `config.py`.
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
- `.gitignore`: the existing bare `data/` pattern would have ignored `src/graph_risk_agent/data/`, `configs/data/` and `tests/data/`. Anchored it to `/data/`.
- `make` is not installed on this Windows machine, so the Makefile targets were not run. The underlying `uv run` commands were run directly.
- Region (`us-east-1`) comes from the existing AWS config and no profile is set. Both are defaults in `configs/agent/default.yaml`.

### Files
Created: `pyproject.toml`, `.python-version`, `Makefile`, `uv.lock`, `configs/config.yaml`, `configs/data/{amazon,yelpchi}.yaml`, `configs/agent/default.yaml`, `src/graph_risk_agent/{__init__,config}.py`, `src/graph_risk_agent/data/{__init__,graph,load}.py`, `src/graph_risk_agent/agent/{__init__,bedrock}.py`, `tests/test_import.py`, `tests/data/test_load.py`, `tests/agent/test_bedrock_smoke.py`, `dev_test/{__init__,phase_1_1}.py`. Modified: `.gitignore`, specs and task files (status, wording).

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
Created: `src/graph_risk_agent/data/{splits,label_view}.py`, `src/graph_risk_agent/results.py`, `configs/split/default.yaml`, `tests/data/{conftest,test_splits,test_label_view}.py`, `tests/test_results.py`, `dev_test/phase_1_2.py`. Modified: `configs/config.yaml`.

### Tests and commands
- `uv run ruff check . && uv run pytest` -> 20 passed, 1 deselected (live); includes phase 1.1's tests
- `uv run python -m dev_test.phase_1_2` -> prints sizes and fraud rates above
- `make lint test`: not run. `make` is not on this shell's PATH.
