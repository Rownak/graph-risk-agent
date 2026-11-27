# Sprint 2: get the same decision from the best GNN, with E1–E3 results in `results/`
Status: outline only. Task detail will be written from what sprint 1 actually built (`dev_docs/execution_logs/sprint-1.md`).
Specs: `spec/SPEC-models.md` (to be written), `spec/capability-map.md`
Scope: LR and XGBoost + graph-feature baselines. GCN on the merged graph, per-relation GraphSAGE, and CARE-GNN, with CARE-GNN timeboxed to the first half of day 2 before falling back to relation-wise GraphSAGE with attention. Per-relation homophily. E1 (main comparison), E2 (relation ablation), E3 (slice analysis with bootstrap CIs). `score-case --model best`.
Deferred: E6 camouflage (stretch, only if time remains). PC-GNN.
End-to-end check: `make eval EXP=e1,e2,e3 && uv run score-case <id> --model best`. The sprint-1 command must still pass.

## Phase 2.1: Tabular baselines (LR, neighbor-aggregate features, XGBoost + graph features)
## Phase 2.2: CARE-GNN, timeboxed to the first half of day 2, or the fallback
## Phase 2.3: GCN and GraphSAGE baselines, completing E1
## Phase 2.4: E2 relation ablation, with per-relation homophily
## Phase 2.5: E3 slice analysis by degree and local homophily
## Phase 2.6: Best-model selection on validation, rescoring the table, `--model best`
## Sprint 2 gate
