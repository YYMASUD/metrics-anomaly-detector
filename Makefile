.PHONY: all help up down restart logs ps test lint ci

all: help

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "} {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

ci: lint test  ## Run lint + test

lint: ## Run ruff + black check
	ruff check .
	black --check .

test: ## Run pytest with coverage
	pytest --cov=detector --cov=alerts --cov=storage --cov=fetch --cov=engine -q

up: ## Start all services (docker compose)
	docker compose up -d

down: ## Stop all services
	docker compose down

restart: down up  ## Restart all services

logs: ## Show service logs
	docker compose logs -f

ps: ## List running containers
	docker compose ps