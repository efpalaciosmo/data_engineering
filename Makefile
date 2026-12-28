# Usage: make <target>. Run `make help` for the list.
PY ?= python
M ?=

.PHONY: help setup test test-fast test-solutions test-module lint fmt lab up down data p1

help:
	@echo "setup           create .venv and install the course package + dev tools"
	@echo "test            grade YOUR exercises (expect failures until you solve them)"
	@echo "test-fast       same, on the Krishiv engine (no JVM, seconds; skips streaming/Delta API tests)"
	@echo "test-solutions  run the same tests against the reference solutions"
	@echo "test-module M=04_pyspark_foundations   grade one module"
	@echo "lint / fmt      ruff check / ruff format"
	@echo "lab             start JupyterLab locally"
	@echo "up / down       start/stop the docker stack (lab + postgres + kafka)"
	@echo "data            download one month of NYC TLC taxi data (for project 1)"
	@echo "p1              run project 1 end to end"

setup:
	$(PY) -m venv .venv
	.venv/bin/pip install -U pip
	.venv/bin/pip install -e ".[dev,krishiv]"

test:
	pytest

test-fast:
	DE_ENGINE=krishiv pytest

test-solutions:
	DE_TARGET=solutions pytest

test-module:
	pytest modules/$(M)

lint:
	ruff check .

fmt:
	ruff format .

lab:
	jupyter lab

up:
	docker compose -f docker/docker-compose.yml --profile all up -d --build

down:
	docker compose -f docker/docker-compose.yml --profile all down

data:
	$(PY) scripts/download_nyc_taxi.py --months 2024-01

p1:
	$(PY) -m projects.p1_batch_medallion.pipeline.run --layer all
