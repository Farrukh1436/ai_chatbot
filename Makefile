.DEFAULT_GOAL := help

# Run Python tools with the flat src/ layout on the path
PYTHON       := PYTHONPATH=src poetry run
COMPOSE      := docker compose
INGEST       ?= src/scripts/ingest.py   # adjust to your ingest script path

.PHONY: help install env db-up db-down db-reset wait-db migrate migration ingest run lint format check test clean init

help:  ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

install:  ## Install dependencies
	poetry install

env:  ## Create .env from .env.example if it doesn't exist
	@test -f .env || (cp .env.example .env && echo "Created .env — fill in your secrets before running")

db-up:  ## Start Postgres (pgvector) in the background
	$(COMPOSE) up -d

db-down:  ## Stop Postgres
	$(COMPOSE) down

db-reset:  ## Wipe the DB volume and rebuild the schema from scratch
	$(COMPOSE) down -v
	$(COMPOSE) up -d
	$(MAKE) wait-db
	$(MAKE) migrate

wait-db:  ## Block until Postgres is accepting connections
	@echo "Waiting for Postgres..."
	@until $(COMPOSE) exec -T postgres sh -c 'pg_isready -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"' >/dev/null 2>&1; do sleep 1; done
	@echo "Postgres is ready"

migrate:  ## Apply database migrations
	$(PYTHON) alembic upgrade head

migration:  ## Create a migration:  make migration m="your message"
	$(PYTHON) alembic revision --autogenerate -m "$(m)"

# ingest:  ## Embed documents into the vector DB
# 	$(PYTHON) python $(INGEST)

run:  ## Run the app at http://localhost:8000
	$(PYTHON) uvicorn main:app --reload

lint:  ## Lint with ruff
	poetry run ruff check src/

format:  ## Format with ruff
	poetry run ruff format src/

check:  ## Run all pre-commit hooks
	poetry run pre-commit run --all-files

test:  ## Run the test suite
	$(PYTHON) pytest

clean:  ## Remove caches
	@find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	@rm -rf .ruff_cache .pytest_cache .mypy_cache
	@echo "Cleaned caches"

init: install env db-up wait-db migrate  ## Bootstrap everything: deps, db, migrations
	@echo ""
	@echo "Project initialized. Next steps:"
# 	@echo "  make ingest   # load documents into the vector DB (needs GOOGLE_API_KEY in .env)"
	@echo "  make run      # start the server"
