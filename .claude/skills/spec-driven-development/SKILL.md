---
name: spec-driven-development
description: Writes and gates a spec before any code. Use when starting a project, feature or module, when requirements are vague, when one request bundles several independently testable capabilities, or when scoping V1 vs. deferred work or a follow-up change to a shipped feature.
---

# Spec-Driven Development

## Purpose

The spec is the single source of truth for what is built, why, and how "done" is measured. No code without an approved spec. Keep specs short: a small feature needs a short spec, but still needs testable acceptance criteria.

## Gated workflow

```
SCOPE MAP ──→ SPECIFY ──→ PLAN ──→ TASKS ──→ IMPLEMENT
     each gate: the human reviews and approves before the next one starts
```

### Phase 0: Capability map (only when needed)

Skip this phase when the request is one capability. Use it when the request bundles several capabilities that could ship and be verified separately:

| Module id | Responsibility | Depends on |
|---|---|---|
| `ingest` | Load and validate source data | — |
| `core` | Main business logic or model | `ingest` |
| `api` | Expose `core` to clients | `core` |

Build order: `ingest → core → api`

- Use stable kebab-case module ids; never rename them mid-project.
- Dependencies point one way. Two modules that need each other are one module.
- Interface contracts belong in the provider module's spec.

The human approves the map before any module spec is written. Save it as `spec/capability-map.md`, and each module spec as `spec/SPEC-<module>.md`.

### Phase 1: Specify

**List your assumptions first**, then let the human correct them:

```
ASSUMPTIONS:
1. <platform / runtime>
2. <data source or storage>
3. <primary success metric>
4. <deployment target>
→ Correct me now or I'll proceed with these.
```

Never fill in an ambiguous requirement silently. Turn vague asks into testable criteria:

```
REQUIREMENT: "Make search better"
SUCCESS CRITERIA:
- nDCG@10 improves ≥ 5% on the held-out query set
- p95 latency stays < 300 ms
- No regression on the existing integration tests
→ Are these the right targets?
```

**Spec template**, one per feature or module:

```markdown
# Spec: <name> — V1
Status: proposed | approved | implemented

## Objective
What it does, why, who it serves, and which goal or metric it moves.

## Validation protocol            (research/ML work only)
Hypothesis, baselines, data splits/seeds, metric(s), falsification
criterion, result artifact.

## Interfaces
Inputs/outputs and contracts with neighboring modules.

## Commands
Full commands with flags: build, test, lint, run, deploy.

## Project structure
Where source, tests, configs, docs and infrastructure live.

## Code style
One real snippet plus key conventions (naming, typing, formatting).

## Testing strategy
Framework, test locations, coverage expectations, and which test levels
cover which concerns.

## Boundaries
- Always: run tests before commits; follow conventions; log configs
  with results
- Ask first: new dependencies; schema, API or metric changes; new
  infrastructure; CI changes
- Never: commit secrets; remove failing tests without approval;
  fabricate or hand-edit results

## Success criteria
Specific, testable conditions.

## Out of scope (deferred)
One line each: what, and why it is deferred.

## Open questions
```

If the project already uses a spec tool (e.g. OpenSpec), keep its format and storage conventions. This skill owns the clarification, content and approval gates.

**Stop after writing a spec.** Summarize it, list the open questions, ask for approval, and **end the turn**. Planning starts only after approval, in a later turn.

### Phases 2–4: Plan, tasks, implement

After approval, hand off to `planning`, then `incremental-implementation`. The plan index goes in `tasks/plan.md` and each sprint's tasks in `tasks/sprint-N.md`. Each task needs acceptance criteria, a verification step (a test command, build or check), and touches at most about 5 files. Build modules in map order, one task at a time.

## Keeping specs alive

- When a decision changes, update the spec first, then the code.
- New ideas mid-build go under **Out of scope (deferred)**. Don't grow V1.
- A change to a shipped feature gets a delta spec, `spec/SPEC-<module>-<change>.md`, covering only Objective, Current behavior, New behavior, Success criteria (including what must not change) and Boundary deltas. After it ships, fold it into the original spec and set `Status: implemented`.
- Commit specs, and reference the spec section in each commit or PR.

## Verification before implementing

- [ ] A capability map was approved if the request bundles several capabilities, and each module spec traces to it
- [ ] All relevant template sections are filled
- [ ] Success criteria are specific and testable
- [ ] Boundaries are defined (Always / Ask first / Never)
- [ ] Deferred ideas are recorded, not silently dropped or added
- [ ] The human approved the spec in a later turn than the one that wrote it
