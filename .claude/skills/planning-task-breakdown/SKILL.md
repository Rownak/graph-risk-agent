---
name: planning-task-breakdown
description: Breaks an approved spec into sprints, phases and tasks, where every sprint ends in a working, testable end-to-end product. Use when you have a spec or clear requirements and need an implementation plan, when work feels too large to start, when scope must be estimated, or when parallel work is possible.
---

# Planning

## Purpose

Turn a spec into a plan that an agent can execute reliably. The plan uses a three-level hierarchy:

```
Sprint  → a usable product increment, working and testable end to end
  Phase → a group of related tasks that ends at a checkpoint
    Task → one small, verifiable change (one focused session)
```

**Sprint 1 builds the smallest complete MVP**: the thinnest path through the whole system that a user can run end to end. Each later sprint adds a capability without breaking what already works.

**Skip when:** the change touches one file with obvious scope, or the spec already contains well-defined tasks.

## Process

### 1. Read before planning (no code)

Work read-only. Read the spec and the relevant code, note existing patterns and conventions, map the dependencies between components, and list risks and unknowns. The output of this skill is a plan, not an implementation.

### 2. Define sprint outcomes

Write one outcome sentence per sprint, phrased as what a user can do at the end:

```
Sprint 1 (MVP): A user can upload a CSV and see a summary report.
Sprint 2:       A user can filter the report and export it.
Sprint 3:       Reports refresh automatically on new uploads.
```

Each sprint must:

- Deliver a complete workflow, not a layer (never "Sprint 1: database")
- Be demonstrable with one end-to-end check
- Keep every earlier sprint's workflow working (regression check)
- List what it leaves out on purpose (deferred to a later sprint)

### 3. Map dependencies and order phases

Within a sprint, build foundations first and follow the dependency graph bottom-up:

```
Data model → core logic → interface (API/CLI/UI) → end-to-end wiring
```

Slice vertically: each phase should extend a working path, not finish an entire layer. Put the riskiest or most uncertain piece in the earliest phase so failure shows up early. When two parts must develop in parallel, define the contract between them first.

### 4. Write tasks

```markdown
#### Task <S.P.N>: <short title, no "and">
**Description:** One or two sentences on what changes and why.
**Acceptance criteria:**
- [ ] <specific, testable condition>
- [ ] <specific, testable condition>
**Verification:** <test command, build, or manual check>
**Dependencies:** <task ids, or None>
**Files likely touched:** <paths>
**Size:** XS | S | M
```

| Size | Files | Example |
|---|---|---|
| XS | 1 | Add a validation rule |
| S | 1–2 | Add one endpoint or function |
| M | 3–5 | One feature slice |
| L+ | 5+ | **Too large. Split it.** |

Split a task when it needs more than one focused session, needs more than 3 acceptance criteria, spans independent subsystems, or has "and" in its title.

### 5. Add checkpoints

End every phase with a checkpoint, and every sprint with a sprint gate:

```markdown
#### Checkpoint: Phase <S.P>
- [ ] Tests pass and the build is clean
- [ ] The path built so far works

#### Sprint <S> gate
- [ ] The end-to-end workflow for the sprint outcome works
- [ ] All earlier sprints' workflows still work
- [ ] All acceptance criteria are met
- [ ] Human reviewed before the next sprint starts
```

## Output

The plan is split so that each session loads only what it needs:

```
tasks/
├── plan.md       # one-page index: overview, decisions, sprint table, risks
├── sprint-1.md   # phases → tasks (with checkboxes) → checkpoints → gate
├── sprint-2.md
└── ...
```

- `plan.md` is the only cross-sprint file. Its sprint table lists every sprint's outcome, status and end-to-end command, which the sprint gate uses for regression checks.
- Each `sprint-N.md` holds the full tasks for that sprint, with checkboxes. There is no separate todo file, so nothing drifts.
- Write `plan.md` and all sprint outcomes up front. Write the task detail for Sprint 1 in full, and for later sprints when they come up, so their tasks reflect what earlier sprints actually built. A sprint file that isn't detailed yet holds its outcome, scope and phase names only.

Create `tasks/` if needed. If the project designates an issue tracker, create one item per task there instead of checkboxes, link dependencies with the tracker's own mechanism, and keep an ordered list of the item IDs in the sprint file.

**Never overwrite an incomplete plan.** If `tasks/plan.md` or a sprint file already has unchecked tasks:

- Same work being revised → update the files in place.
- Different work → stop and ask. Those tasks may be mid-build in another session.

### `plan.md` template

```markdown
# Implementation Plan: <name>
Source specs: <paths>

## Overview
One paragraph: what we are building and the sprint sequence.

## Architecture decisions
- <decision> — <rationale>

## Sprints
| Sprint | Outcome (a user can…) | Status | End-to-end command | File |
|---|---|---|---|---|
| 1 | <MVP outcome> | not started | `<command>` | sprint-1.md |
| 2 | <outcome> | not started | `<command>` | sprint-2.md |

## Risks and mitigations
| Risk | Impact | Mitigation |
|---|---|---|

## Open questions
```

### `sprint-N.md` template

```markdown
# Sprint <N>: <outcome>
Specs: <paths> · Scope: <in> · Deferred: <out>
End-to-end check: `<command>` → <expected result>

## Phase <N.1>: <name>
#### - [ ] Task <N.1.1>: <title>
<task fields from step 4>
#### - [ ] Checkpoint <N.1>
<checkpoint items>

## Phase <N.2>: <name>
…

## Sprint <N> gate
<gate items from step 5>
```

## Parallel work

- **Safe to parallelize:** independent slices, tests for code that already exists, docs
- **Must be sequential:** schema migrations, shared state, dependency chains
- **Coordinate first:** work that shares a contract (define the contract, then split the work)

## Red flags

- A sprint whose outcome is a layer instead of a usable workflow
- A sprint gate without an end-to-end check, or without a regression check of earlier sprints
- Tasks with no acceptance criteria or no verification step
- L or XL tasks left unsplit
- Implementation started before the plan is written and approved
- An incomplete plan for different work overwritten without asking

## Verification

- [ ] Every sprint has a one-sentence, user-facing outcome, and Sprint 1 is the smallest complete MVP
- [ ] Every task has acceptance criteria, a verification step and dependencies, and touches ≤ ~5 files
- [ ] Every phase ends in a checkpoint, and every sprint in a gate with end-to-end and regression checks
- [ ] `tasks/plan.md` has the sprint table with an end-to-end command per sprint, and the current sprint's file has full task detail
- [ ] The human reviewed and approved the plan
