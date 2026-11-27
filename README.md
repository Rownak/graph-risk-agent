# graph-risk-agent
GNN-based fraud-ring detection on a heterogeneous e-commerce graph, paired with an LLM agent that gathers evidence, recommends risk decisions with citations, and auto-resolves cases only above a calibrated confidence threshold.

## Project docs

- [docs/project_description.md](docs/project_description.md): the MVP description, covering the problem, hypotheses H1–H6, experiments E1–E6, metrics, AWS scope and the 6-day plan.
- [spec/](spec/): the capability map (`data → models → decision → agent → deploy`) and one spec per module. These define interfaces and success criteria.
- [tasks/](tasks/): [plan.md](tasks/plan.md) is the sprint index, and `sprint-N.md` files hold the tasks and checkpoints for each sprint.
