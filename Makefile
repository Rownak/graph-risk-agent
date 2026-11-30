DATASET ?= amazon

.PHONY: train test lint

# Full sprint-1 pipeline: load -> splits -> XGBoost (seeds 0-4) -> calibration -> scores table.
# Splits are created on first use by the XGBoost step.
train:
	uv run python -m user_graph_fraud_review_agent.models.xgb --seeds 0-4 dataset=$(DATASET)
	uv run python -m user_graph_fraud_review_agent.decision.calibrate dataset=$(DATASET)
	uv run python -m user_graph_fraud_review_agent.decision.batch_score dataset=$(DATASET)

test:
	uv run pytest

lint:
	uv run ruff check .
