---
name: incremental-implementation
description: Executes an approved plan task by task and phase by phase, keeping the system working after every step and validating the full end-to-end workflow before a sprint is marked complete. Use when picking up the next task from a plan, implementing any multi-file change, or when about to write a lot of code at once.
---

# Incremental Implementation

## Purpose

Build in thin, verified steps. Each task leaves the system working, each phase ends at a passing checkpoint, and each sprint ends with the whole product working end to end, including everything earlier sprints delivered.

**Skip when:** the change is a single function in a single file with minimal scope.

## The cycle

```
Task:   implement → test → verify → commit → mark done
Phase:  all tasks done → run checkpoint → fix or continue
Sprint: all phases done → end-to-end + regression check → human review
```

### Per task

1. **Read** `tasks/plan.md` and the current `tasks/sprint-N.md` only, then the task's acceptance criteria and the files it lists. Confirm its dependencies are done.
2. **Implement** the smallest complete change that meets the criteria.
3. **Test:** run the relevant tests, and write a test if none covers the change.
4. **Verify:** the build, type checks and lint pass, and the acceptance criteria are met.
5. **Commit** one logical change with a descriptive message.
6. **Track:** tick the task in `tasks/sprint-N.md` (or the tracker), with a one-line note if something changed.

### Per phase

Run the phase checkpoint from the plan. If it fails, fix it before starting the next phase. Never carry a broken checkpoint forward.

### Per sprint (the gate)

A sprint is complete only when all of these pass:

- [ ] The sprint's end-to-end workflow runs from a clean start (fresh install, clean data or environment, as relevant)
- [ ] Every earlier sprint's end-to-end command in the `tasks/plan.md` sprint table still works (regression check)
- [ ] The full test suite and the build pass
- [ ] Every acceptance criterion in the sprint is met
- [ ] No uncommitted changes remain
- [ ] The human reviewed the result

Report the gate result with evidence (commands run, outputs, what was checked by hand), then stop for review. After approval, set the sprint's status to done in the `plan.md` sprint table. If the next sprint file has no task detail yet, hand back to `planning` to write it before starting.

## Rules

**0. Simplicity first.** Build the simplest thing that meets the criteria. Prefer three plain similar lines to a premature abstraction, and write no code for hypothetical future needs. After writing, ask whether it could be shorter or plainer.

**1. Scope discipline.** Touch only what the task needs. Don't clean up nearby code, refactor unrelated files, or add features "while I'm here". Log anything you notice instead:

```
NOTICED BUT NOT TOUCHING:
- <file>: <issue> (unrelated to this task)
→ Add as tasks?
```

**2. One thing at a time.** One logical change per commit. Keep refactors and features in separate commits.

**3. Keep it working.** After every task the project builds and existing tests pass. Never leave the codebase broken between tasks.

**4. Hide incomplete work.** If a capability spans several tasks, keep it behind a flag or an unexposed path, off by default, until the sprint gate passes.

**5. Safe defaults.** New options default to the conservative, opt-in behavior.

**6. Rollback-friendly.** Every commit can be reverted on its own. Prefer additive changes. Pair schema migrations with rollbacks. Don't delete and replace something in the same commit.

## When things go wrong

- **A task is bigger than planned:** stop, split it in the sprint file, and continue.
- **A checkpoint or regression check fails:** fix it before any new work. If the fix changes scope, update the plan and tell the human.
- **The plan or spec looks wrong:** stop and raise it. Don't silently diverge.

## Verification habits

- Run each check after any change that could affect it.
- Don't rerun a command that just passed on unchanged code; it adds no information.
- Show evidence when reporting results. "It should work" is not evidence.

## Red flags

- More than ~100 lines written without running tests
- Several unrelated changes in one commit, or large uncommitted changes piling up
- Starting the next phase with a failing checkpoint
- Marking a sprint complete without an end-to-end run or a regression check of earlier sprints
- Files touched outside the task's scope
- Abstractions or utilities built for a single use
- Progress not recorded in the task list
