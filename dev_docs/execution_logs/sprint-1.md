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
