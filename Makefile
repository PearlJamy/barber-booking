.DEFAULT_GOAL := help
BE := cd backend &&
FE := cd frontend &&

.PHONY: help install fmt lint typecheck test build check up down migrate

help: ## Show available targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

install: ## Install backend and frontend dependencies
	$(BE) uv sync --frozen
	$(FE) npm ci

fmt: ## Format all code
	$(BE) uv run ruff format . && uv run ruff check --fix .
	$(FE) npm run format

lint: ## Lint (ruff, import contracts, eslint, prettier, module size)
	$(BE) uv run ruff check . && uv run ruff format --check . && uv run lint-imports
	$(FE) npm run lint && npm run format:check
	python3 scripts/check_max_lines.py

typecheck: ## mypy --strict and tsc
	$(BE) uv run mypy src tests migrations
	$(FE) npm run typecheck

test: ## Run tests with coverage (integration tests need Docker)
	$(BE) uv run pytest --cov
	$(FE) npm test

build: ## Build frontend bundle and Docker images
	$(FE) npm run build
	docker compose build

check: lint typecheck test ## Everything CI runs except image builds

up: ## Start postgres, backend and frontend
	docker compose up --build -d

down: ## Stop the stack
	docker compose down

migrate: ## Apply migrations to the local database
	$(BE) uv run alembic upgrade head
