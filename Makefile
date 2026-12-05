# PatchPilot developer tasks. Override PYTHON for a specific interpreter, e.g. `make test PYTHON=python3.12`.
PYTHON ?= python
IMAGE  ?= patchpilot:latest
BENCH_CASES ?= bench/cases
BENCH_OUT   ?= reports/bench.json

.PHONY: help install lint test bench docker

help:
	@echo "Targets: install lint test bench docker"

install:
	$(PYTHON) -m pip install -e ".[dev]"

lint:
	$(PYTHON) -m ruff check .

test:
	$(PYTHON) -m pytest

# Live benchmark: makes real LLM calls and needs DEEPSEEK_API_KEY (env or .env).
bench:
	$(PYTHON) -m patchpilot bench $(BENCH_CASES) --out $(BENCH_OUT)

docker:
	docker build -t $(IMAGE) .
