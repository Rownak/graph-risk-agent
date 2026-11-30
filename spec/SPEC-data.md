# Spec: data: V1
Status: approved

## Objective
A dataset-agnostic data layer. It loads a multi-relation fraud graph from a `.mat` file chosen by config, verifies its stats, builds the fixed 5-seed stratified splits, and exposes a train-labels-only label view. Every later module takes a neutral `Graph` and never hard-codes a dataset's relation names, feature count or unlabeled range. It serves E1–E3 (splits, features, edges) and E5 (the label view the agent tools may see, which prevents label leakage). Sprint 1 runs the full pipeline on Amazon. YelpChi is added as a config plus a loader stats test. Any future dataset in the same `.mat` layout needs only a new YAML file.

## Validation protocol
Not a hypothesis test. Correctness is checked by the stats on load (compared with the config's `expected` block) and by split and leakage invariants.

## Datasets (verified on the actual files)
| | Amazon | YelpChi |
|---|---|---|
| File | `data/raw/Amazon/Amazon.mat` | `data/raw/YelpChi/YelpChi.mat` |
| Nodes N, features F | 11,944, 25 | 45,954, 32 |
| `.mat` keys | `features`, `label`, `net_upu`, `net_usu`, `net_uvu` (also `homo`) | `features`, `label`, `net_rur`, `net_rtr`, `net_rsr` (also `homo`) |
| Edges (both directions, as stored) | 351,216 / 7,132,958 / 2,073,474 | 98,630 / 1,147,232 / 6,805,486 |
| Unlabeled nodes | 0–3304 (label 0 is a placeholder; no fraud label there) | none |
| Labeled nodes | 8,639 | 45,954 |
| Fraud rate among labeled | 9.50% | 14.53% |

- All edge counts are exactly 2× the paper's Table 2, because the paper counts each undirected edge once and the files store both directions. Both matrices are symmetric with no self-loops (checked for Amazon; the YelpChi check is part of the loader test).
- **Unlabeled nodes (CARE-GNN convention):** they stay in the graph for message passing and neighbor features. They are excluded from splits, training, calibration, scoring and metrics. The rule is declared in the dataset config, not in code.

## Config (Hydra, YAML)
One file per dataset in the `data` config group, selected with `dataset=<name>` (default in `configs/config.yaml`).

```yaml
# configs/data/amazon.yaml
name: amazon
format: mat
path: data/raw/Amazon/Amazon.mat
mat_keys:                       # not `keys`: that name collides with DictConfig.keys()
  features: features
  label: label
  relations: {upu: net_upu, usu: net_usu, uvu: net_uvu}
unlabeled: {first_n: 3305}        # null when every node is labeled
expected:                         # checked on load; a mismatch raises
  num_nodes: 11944
  num_features: 25
  num_labeled: 8639
  fraud_rate: 0.0950
  fraud_rate_tol: 0.001
  edges: {upu: 351216, usu: 7132958, uvu: 2073474}
```

The splits ratios (0.4 / 0.2 / 0.4) and seeds (0–4) live in a shared config (`configs/split/default.yaml`), so a sweep cannot change them by accident. Model and hyperparameter sweeps use Hydra `--multirun` on the `model` group and are specified in `SPEC-models`.

## Interfaces
- `Graph` (frozen dataclass, numpy only, with no scipy-sparse or DGL types):
  - `name: str`
  - `x`: float32 (N, F)
  - `y`: int8 (N,)
  - `labeled`: bool (N,)
  - `relations`: `dict[str, ndarray]`, each int64 (E, 2) `[src, dst]`. The key order follows the config.
- `load_graph(cfg: DictConfig) -> Graph` takes the `data` config node. It dispatches on `cfg.format` (only `mat` exists in V1). It raises `FileNotFoundError` with the path if the file is missing, and `ValueError` listing each stat that differs from `expected`. It logs N, labeled count, fraud rate and edges per relation.
- `make_splits(graph, seed) -> Split` and `load_splits(graph, seed)`:
  - `Split` holds `train`, `val` and `test`: sorted int64 index arrays, disjoint, stratified 40/20/40 over labeled nodes only.
  - They are saved to `artifacts/<dataset>/splits/seed_{k}.npz` and reloaded if present.
- `train_label_view(graph, split) -> ndarray`: int8 (N,), with 1 or 0 for train nodes and −1 for val, test and unlabeled nodes.
- User IDs are node indices 0…N−1. IDs of unlabeled nodes are rejected by `score-case`.
- Outputs are namespaced: `artifacts/<dataset>/…`, `results/<dataset>/<exp>.json`.

## Commands
- Tests: `uv run pytest tests/data`
- Lint: `uv run ruff check .`
- Dev scripts: `uv run python -m dev_test.phase_1_1`, then `phase_1_2`
- Select a dataset in any entry point: `dataset=yelpchi` (Hydra override)

## Project structure
`src/user_graph_fraud_review_agent/data/{graph,load,splits,label_view}.py`, `src/user_graph_fraud_review_agent/config.py` (`compose_config`), `configs/{config.yaml,data/,split/}`, `tests/data/`, `dev_test/`. `artifacts/` and `data/raw/` are git-ignored.

## Code style
Python 3.11, type hints, Google-style docstrings (CLAUDE.md), ruff. `numpy.random.default_rng(seed)` for all randomness. No dataset names, relation names or sizes in code outside tests and configs.

```python
@dataclass(frozen=True)
class Graph:
    """Library-neutral multi-relation fraud graph."""

    name: str
    x: np.ndarray
    y: np.ndarray
    labeled: np.ndarray
    relations: dict[str, np.ndarray]
```

## Testing strategy
pytest under `tests/data/`. Stats tests read the real `.mat` files for both datasets and are skipped, with a visible reason, if a file is absent. Split and label-view tests run on a small synthetic `Graph`, which also proves the code has no Amazon-specific assumptions (for example, a synthetic graph with different relation names and no unlabeled nodes).

## Boundaries
- Always: fixed seeds 0–4. Check the splits for disjointness and coverage. Never read the test split during tuning. Keep dataset facts in YAML.
- Ask first: any change to the split ratio, the seeds, the `Graph` schema or the `expected` figures. Any new dependency. A new `format` loader.
- Never: commit `data/raw/` or `artifacts/`. Hand-edit the saved splits or an `expected` block to make a check pass.

## Success criteria
- `load_graph` passes on both `dataset=amazon` and `dataset=yelpchi` against their `expected` blocks, and raises a clear error for a missing file and for a wrong expected stat
- `make_splits`: disjoint, covering exactly the labeled nodes, 40/20/40 within 1 node per class, and fraud rates within ±0.5 pp across train, val and test. Same seed gives identical output. Different seeds differ. A second call loads from disk
- `train_label_view`: every val, test and unlabeled node is −1, and every train node equals `y`
- The same split and label-view tests pass on a synthetic graph with different relation names

## Out of scope (deferred)
- Neighbor-aggregate features and per-relation homophily: sprint 2 (E1 hybrid, E2)
- The `homo` merged matrix: the GCN baseline in sprint 2 (it is the union of the relations, so it can be derived)
- DGL or PyG graph conversion: only if a GNN needs it (sprint 2)
- Running the sprint-1 pipeline, `score-case` and the agent on YelpChi: a later sprint (only its config and loader test are in V1)
- Dataset-specific agent text (relation meanings, policy clauses): per-dataset config in `SPEC-agent`
- Loaders for formats other than `.mat`: added when a dataset needs one
- Out-of-time validation: the data has no timestamps (stated limitation)

## Open questions
None. Awaiting approval of this spec.
