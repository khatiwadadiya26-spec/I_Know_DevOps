.PHONY: help setup up down logs test lint clean observability

COMPOSE = docker compose
ENV_FILE = .env

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

setup: ## Copy .env.example to .env (edit before running up)
	@if [ ! -f $(ENV_FILE) ]; then \
		cp .env.example $(ENV_FILE); \
		echo "Created .env from .env.example — edit it before running 'make up'"; \
	else \
		echo ".env already exists, skipping"; \
	fi

up: setup ## Build images and start all services
	$(COMPOSE) up --build -d
	@echo "Frontend: http://localhost:8080"
	@echo "Backend:  http://localhost:8000/docs"

observability: setup ## Start all services + Prometheus + Grafana
	$(COMPOSE) --profile observability up --build -d
	@echo "Grafana:    http://localhost:3000  (admin / see GRAFANA_PASSWORD in .env)"
	@echo "Prometheus: http://localhost:9090"

down: ## Stop and remove containers
	$(COMPOSE) --profile observability down

logs: ## Tail logs for all services
	$(COMPOSE) logs -f

test: ## Run unit tests (no Docker required)
	cd backend && pip install -q -r requirements.txt pytest httpx && pytest test_main.py -v

lint: ## Run flake8 linter
	cd backend && flake8 . --max-line-length=100 --exclude=__pycache__,test_main.py

clean: ## Remove containers, volumes, and built images
	$(COMPOSE) --profile observability down -v --rmi local
