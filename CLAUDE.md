# CLAUDE.md

## Project
user-graph-fraud-review-agent: GNN-based fraud-ring detection on a multi-relation user graph, plus an evidence-grounded LLM agent that auto-resolves review cases only above a calibrated confidence threshold.

- Source of truth: `docs/project-description.md` (problem, hypotheses H1–H6, experiments E1–E6, metrics, AWS scope, deferred list).
- Specs: `spec/`. Plan index: `tasks/plan.md` (sprint table with status and end-to-end commands). Tasks: `tasks/sprint-N.md`.

## Workflow
- DEFINE → `spec/` (spec-driven-development) → PLAN → `tasks/` (planning) → BUILD (incremental-implementation).
- No code without an approved spec and plan. Stop at every phase checkpoint and sprint gate for review.
- Work one sprint per session. Read `tasks/plan.md`, the current `tasks/sprint-N.md`, and only the spec and files the current task needs. Don't load other sprint files.

## Research rules
- Fixed splits, seeds 0–4. Report mean ± std, never single-seed numbers.
- Tune on the validation set only. Never touch the test set during tuning.
- Every result is written to `results/<exp>.json` with its config and git hash. Never hand-edit results.
- A negative result is a finding. Never tweak until a hypothesis "passes".
- If a result looks too good, check for leakage before reporting it.

## Constraints
- 6-day MVP. Anything not in the spec goes to Out of scope (deferred).
- AWS: only the resources listed in `spec/SPEC-deploy.md`. Never put credentials or `.env` files in the repo.
- Python 3.11, uv, ruff, pytest. Ask before adding dependencies.

## Git
- Only perform Git actions when explicitly instructed.
- If asked to "git add and write a commit message", stage the relevant files (`git add`) and provide a concise, descriptive commit message.
- Start commit messages with the sprint and phase number, e.g. `[Sprint-2.3]`.
- Write commit messages as bullet points, not a paragraph.
- **Do not create a Git commit (`git commit`)**. The developer will review and commit manually.

## When stuck
Ask instead of guessing on:
- record or schema changes (graph data, scores table, tool or agent output schemas)
- ambiguous spec details
- anything that would touch an interface defined in a spec
- changes to splits, seeds, metrics or the capability map
- any AWS resource not in the deploy spec

## Documentation
- Write Google-style docstrings for every module, class, and public function or method.
- Class docstrings: purpose, responsibility, and how the class fits into the overall architecture.
- Function and method docstrings: purpose, arguments, return values, and side effects (if any).
- Add concise comments only for non-obvious logic or design decisions. Explain **why**, not **what**.
- Keep documentation updated with code changes.

## Testing
- After completing each phase, add pytest tests for it under `tests/` and run them with `uv run pytest`.
- All tests, including those from earlier phases, must pass before the phase is considered done.
- Also write a short developer-run script per phase in `dev_test/` (e.g. `phase_1_2.py`): a few lines with no assertion framework. Run it with `uv run python -m dev_test.phase_1_2` from the repo root.
- At each sprint gate, run every end-to-end command in the `tasks/plan.md` sprint table up to the current sprint (regression check).
- Report the test commands and results in the execution log.

## Task Execution Summary
After completing each task phase, create or update `dev_docs/execution_logs/sprint-N.md` with a brief summary:

- What was implemented or changed.
- How the task was completed (approach, key decisions, and implementation details).
- Files modified or created.
- Challenges, ambiguity, assumptions, or limitations encountered.
- Results produced (`results/*.json` paths and headline metrics, mean ± std).
- CLI commands to test and run the current phase.
- Keep the summary concise and focused on helping the developer understand the completed work and current project state.
