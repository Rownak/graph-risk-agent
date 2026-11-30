# Git Workflow — graph-risk-agent

A simple branching workflow for building the MVP in [tasks/plan.md](../tasks/plan.md). Commands are for you to run. Claude Code does not run `git commit`, per CLAUDE.md.

| Branch | Purpose |
|---|---|
| `main` | Stable, demo-ready code only. It changes only through a merge from `dev`. |
| `dev` | Integration branch. Each finished sprint is merged here. |
| `sprint/<n>-<name>` | One short-lived branch per sprint, created from `dev`. |

```
main ──●──────────────────────────────────────────●── v0.1.0
        \                                        /
dev      ●───●──────●──────●──────●──────●──────●
              \    / \    / \    / ...
sprint/1-mvp   ●──●   ●──●   ●──●
```

---

## 1. One-Time Setup

The repository already exists with `main` and two commits. Commit the pending planning files first, then create `dev`.

```bash
cd d:/projects/llm/agent/graph-risk-agent
git status                    # pending: .gitignore, tasks/plan.md, tasks/sprint-1.md, spec/SPEC-data.md

# Check that secrets, the virtual environment, data and caches are ignored
cat .gitignore                # must cover .env, .venv/, __pycache__/, data/raw/, artifacts/

git add .gitignore tasks/ spec/
git commit -m "[Sprint-0.2] Update plan, sprint 1 tasks and data spec
- Refine tasks/plan.md and tasks/sprint-1.md
- Add spec/SPEC-data.md
- Update .gitignore"

# Create the integration branch
git switch -c dev
```

**Optional: push to GitHub.**

```bash
gh repo create graph-risk-agent --private --source . --remote origin
git push -u origin main
git push -u origin dev
```

> **Tip:** the Python project lives at the repository root. In Sprint 1, run `uv init --app --python 3.11 .` here instead of creating a subfolder.

## 2. Sprint Loop (repeat for each sprint)

| Sprint | Branch name |
|---|---|
| 1 | `sprint/1-mvp` |
| 2 | `sprint/2-gnn` |
| 3 | `sprint/3-agent` |
| 4 | `sprint/4-deploy` |
| 5 | `sprint/5-writeup` |

```bash
# 1. Start the sprint from the latest dev
git switch dev
git pull                      # only if a remote is set up
git switch -c sprint/1-mvp

# 2. Work in small commits, one per task or phase, as you check off tasks in tasks/sprint-1.md
git add <files>
git commit -m "[Sprint-1.1] Init uv project and add dependencies
- Run uv init and add the approved sprint 1 runtime packages
- Add ruff and pytest as dev dependencies"
git commit -m "[Sprint-1.2] Add Amazon .mat loader
- Load data/raw/Amazon/Amazon.mat with scipy.io
- Add loader stats test"

# 3. Before merging, complete the sprint gate:
#    - uv run pytest (all tests, including earlier sprints)
#    - every end-to-end command in the tasks/plan.md sprint table up to this sprint
#    - dev_docs/execution_logs/sprint-N.md is updated
#    - the sprint status in tasks/plan.md and the checklist in tasks/sprint-N.md are ticked
git add tasks/ dev_docs/
git commit -m "[Sprint-1.9] Mark sprint 1 complete
- Tick the sprint 1 checklist
- Update the status in tasks/plan.md"

# 4. Merge into dev, keeping the sprint visible in history
git switch dev
git merge --no-ff sprint/1-mvp -m "merge: sprint 1 - local MVP (XGBoost, 1-tool agent, confidence gate)"
git push                      # only if a remote is set up

# 5. Delete the finished sprint branch
git branch -d sprint/1-mvp
```

Merge messages for the other sprints:

| Sprint | Merge message |
|---|---|
| 2 | `merge: sprint 2 - best GNN and E1-E3 results` |
| 3 | `merge: sprint 3 - 4-tool agent, cost-based thresholds, E4-E5` |
| 4 | `merge: sprint 4 - AWS deployment` |
| 5 | `merge: sprint 5 - README, model card and demo` |

**Using pull requests instead of local merges (optional):** push the sprint branch with `git push -u origin sprint/1-mvp`, then open a pull request with `gh pr create --base dev --fill` and merge it with `gh pr merge --merge --delete-branch`.

## 3. Release: Merge `dev` into `main`

Do this only after Sprint 5 has passed every verification checkbox (`make test && make eval EXP=all` from a clean clone).

```bash
git switch main
git merge --no-ff dev -m "release: graph-risk-agent MVP v0.1.0"
git tag -a v0.1.0 -m "First working demo"
git push origin main --tags   # only if a remote is set up
git switch dev                # keep developing on dev
```

Optional: also tag each sprint gate on `dev` (for example `git tag sprint-1-done`) so results in `results/*.json` can be traced to a git hash.

## 4. Conventions

- **Commit messages:** start with the sprint and phase number, for example `[Sprint-2.3]`. Write the body as bullet points, not a paragraph. Claude Code stages files and suggests the message. You review and run `git commit`.
- **Never commit** `.env`, AWS credentials, `.venv/`, `data/raw/`, or large generated artifacts. They are already in `.gitignore`.
- **Results:** `results/<dataset>/<exp>.json` files are written by the code with their git hash. Never hand-edit them. Commit them on the sprint branch after the run, with a clean working tree, so the recorded hash is correct.
- **Keep `main` stable:** don't commit to it directly. Fixes go through `dev`. For a fix on `dev`, use a `fix/<topic>` branch.
- **If a merge conflict happens:** fix the files, then run `git add <file>` and `git commit` to finish the merge.
- **Check where you are** with `git status` and `git log --oneline --graph --all`.

## 5. Revert a Release

Run these from the repo root. Check first, because the right undo depends on whether you pushed.

```bash
git switch main
git log --oneline --graph -5     # the top commit should be "release: graph-risk-agent MVP v0.1.0"
git tag                          # v0.1.0 should be listed
```

**1. Undo locally**
```bash
git tag -d v0.1.0
git reset --hard HEAD^           # moves main back to the commit before the merge
```
`HEAD^` is main's previous tip (the merge's first parent). If the log above shows anything else on top, stop and use that commit's hash instead.

**2. Undo on the remote, only if you ran the push**
```bash
git push origin :refs/tags/v0.1.0          # delete the remote tag
git push --force-with-lease origin main    # rewind remote main
```
This rewrites the remote `main`. It's fine for a solo demo. If anyone else has pulled it, use `git revert -m 1 <merge-hash>` instead of the reset and force-push. Be aware that re-merging `dev` later then needs you to revert that revert first.

**3. Fix on `dev`, then redo the release**
```bash
git switch dev
# edit README.md
git add README.md
git commit -m "[Sprint-5.9] Update README
- Fix the quick-start instructions"

git switch main
git merge --no-ff dev -m "release: graph-risk-agent MVP v0.1.0"
git tag -a v0.1.0 -m "First working demo"
git push origin main --tags
```

**Shortcut:** you can skip the undo. Commit the fix on `dev`, merge it into `main`, then move the tag with `git tag -f -a v0.1.0 -m "First working demo"`. If the tag was pushed, follow with `git push -f origin v0.1.0`. This leaves the earlier merge in history, which is harmless.
