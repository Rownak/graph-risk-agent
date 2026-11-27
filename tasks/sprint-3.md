# Sprint 3: get decisions from the full 4-tool agent with cost-based thresholds, with E4–E5 results
Status: outline only.
Specs: `spec/SPEC-decision.md`, `spec/SPEC-agent.md`
Scope: E4, meaning the cost matrix (missed fraud ≈ 10× a wrong block, swept), K-constrained t_r and t_b compared against a 0.5 cutoff, and a fixed-K review band that replaces the sprint-1 band. A policy document of 5–8 clauses. The neighborhood evidence, ring summary and policy lookup tools, all using train labels only. Agent variants (a) score-only, (b) no-tools LLM, (c) tool-grounded. E5: about 300 test cases from the E4 band, τ chosen on a disjoint validation sample, automation–precision curves with Wilson CIs, and an LLM-judge faithfulness audit.
Deferred: the human-labeled gold set. The Haiku 5.5 comparison, unless time remains.
End-to-end check: `make eval EXP=e4,e5 && uv run score-case <id>` → JSON with a clause and cited evidence. The sprint 1–2 commands must still pass.

## Phase 3.1: E4 calibration and the cost-based threshold policy
## Phase 3.2: The policy document and policy lookup tool
## Phase 3.3: Neighborhood evidence and ring summary tools
## Phase 3.4: The 4-tool agent and agent variants (a)–(c)
## Phase 3.5: E5, with the τ sweep on validation, the test curve, Wilson CIs and the faithfulness audit
## Sprint 3 gate
