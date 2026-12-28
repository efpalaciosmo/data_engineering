# Usage: make <target>. Run `make help` for the list.
UV ?= uv
# podman-compose runs through uvx, so there is nothing to install. Override with COMPOSE="docker compose".
COMPOSE ?= uvx podman-compose@1.6.0
CF = -f docker/docker-compose.yml
CMD ?= bash
# The long running learning container. Used directly for inspect/stop/logs.
CONTAINER ?= podman
LEARN = de-learn
SITE_PORT ?= 8000
JUPYTER_PORT ?= 8888
export SITE_PORT JUPYTER_PORT
# Ports are published only when asked (PORTS=--service-ports), so a box never clashes with what you run.
PORTS ?=
M ?=

.PHONY: help setup start stop logs local test test-fast test-solutions test-module test-sql docs site serve lint fmt image box lab up down data p1

help:
	@echo "setup           first time: build the course container and start it (site + JupyterLab)"
	@echo "start / stop    start or stop that container on later days"
	@echo "logs            what the learning container is printing"
	@echo "local           without the container: create .venv with uv (course package, dev tools, Krishiv)"
	@echo "test            grade YOUR exercises (expect failures until you solve them)"
	@echo "test-fast       same, on the Krishiv engine (no JVM, seconds; skips streaming/Delta API tests)"
	@echo "test-solutions  run the same tests against the reference solutions"
	@echo "test-module M=04_pyspark_foundations   grade one module"
	@echo "test-sql        grade the SQL module (30 exercises, easy to hard)"
	@echo "docs            re-run the examples in the lessons and paste their real output"
	@echo "serve           build the course web site and serve it on http://localhost:8000"
	@echo "site            only build it, into build/site"
	@echo "lint / fmt      ruff check / ruff format"
	@echo "image           build the course container with podman (Java, Spark, Delta, CLIs)"
	@echo "box             a shell inside the container, or one command: make box CMD='make test-solutions'"
	@echo "up / down       start/stop Postgres and Redpanda for projects 2 and 3"
	@echo "data            download one month of NYC TLC taxi data (for project 1)"
	@echo "p1              run project 1 end to end"

setup: image stop start

start:
	@if [ "$$($(CONTAINER) inspect -f '{{.State.Running}}' $(LEARN) 2>/dev/null)" != true ]; then \
		$(CONTAINER) rm -f $(LEARN) >/dev/null 2>&1; \
		$(COMPOSE) $(CF) --profile lab run -d --service-ports --name $(LEARN) lab sh docker/start.sh >/dev/null; \
	fi
	@for i in $$(seq 60); do \
		curl -fs -o /dev/null http://localhost:$(SITE_PORT) && curl -fs -o /dev/null http://localhost:$(JUPYTER_PORT)/api && break; \
		[ $$i = 60 ] && { echo "The container did not answer. See: make logs"; exit 1; }; sleep 1; \
	done
	@echo "Course:     http://localhost:$(SITE_PORT)"
	@echo "JupyterLab: http://localhost:$(JUPYTER_PORT)"
	@echo "Shell:      make box          Stop: make stop"

stop:
	@$(CONTAINER) rm -f $(LEARN) >/dev/null 2>&1 || true

logs:
	$(CONTAINER) logs -f $(LEARN)

local:
	$(UV) sync --extra krishiv

test:
	$(UV) run pytest

test-fast:
	DE_ENGINE=krishiv $(UV) run --extra krishiv pytest

test-solutions:
	DE_TARGET=solutions $(UV) run pytest

test-module:
	$(UV) run pytest modules/$(M)

test-sql:
	$(UV) run pytest -q modules/01_sql_for_data_engineering

docs:
	$(UV) run --extra krishiv python scripts/render_examples.py

site:
	$(UV) run python scripts/build_site.py

serve:
	$(UV) run python scripts/build_site.py --serve

lint:
	$(UV) run ruff check .

fmt:
	$(UV) run ruff format .

image:
	$(COMPOSE) $(CF) --profile lab build lab

box:
	$(COMPOSE) $(CF) --profile lab run --rm $(PORTS) lab $(CMD)

lab: start

up:
	$(COMPOSE) $(CF) --profile oltp --profile stream up -d

down:
	$(COMPOSE) $(CF) --profile oltp --profile stream down

data:
	$(UV) run python scripts/download_nyc_taxi.py --months 2024-01

p1:
	$(UV) run python -m projects.p1_batch_medallion.pipeline.run --layer all
