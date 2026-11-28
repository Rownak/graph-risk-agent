DATASET ?= amazon

.PHONY: train test lint

train:
	@echo "train: stub, wired in task 1.5.1"

test:
	uv run pytest

lint:
	uv run ruff check .
