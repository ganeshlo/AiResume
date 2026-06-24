# ──────────────────────────────────────────────────────────────
# SmartHire AI — Developer Makefile
# ──────────────────────────────────────────────────────────────
.DEFAULT_GOAL := help
SHELL := /bin/bash

DC := docker compose
BACKEND := $(DC) exec backend
FRONTEND := $(DC) exec frontend

# ─── Help ─────────────────────────────────────────────────────
help: ## Show this help
	@awk 'BEGIN {FS = ":.*##"; printf "\nUsage: make \033[36m<target>\033[0m\n\nTargets:\n"} \
		/^[a-zA-Z_-]+:.*?##/ { printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

# ─── Stack lifecycle ──────────────────────────────────────────
up: ## Start full stack (detached)
	$(DC) up -d --build

down: ## Stop & remove containers
	$(DC) down

restart: ## Restart all services
	$(DC) restart

logs: ## Tail logs
	$(DC) logs -f --tail=100

ps: ## List services
	$(DC) ps

# ─── Backend ──────────────────────────────────────────────────
migrate: ## Apply DB migrations
	$(BACKEND) python manage.py migrate

makemigrations: ## Create new migrations
	$(BACKEND) python manage.py makemigrations

superuser: ## Create Django superuser
	$(BACKEND) python manage.py createsuperuser

shell: ## Django shell_plus
	$(BACKEND) python manage.py shell_plus

seed: ## Load demo data
	$(BACKEND) python manage.py loaddata fixtures/seed.json

collectstatic: ## Collect static files
	$(BACKEND) python manage.py collectstatic --noinput

# ─── Testing ──────────────────────────────────────────────────
test: test-backend test-frontend ## Run all tests

test-backend: ## Backend tests + coverage
	$(BACKEND) pytest --cov=apps --cov-report=term-missing

test-frontend: ## Frontend tests
	$(FRONTEND) npm test -- --watchAll=false

# ─── Linting / formatting ─────────────────────────────────────
lint: lint-backend lint-frontend ## Lint everything

lint-backend:
	$(BACKEND) ruff check apps/ core/ config/
	$(BACKEND) black --check apps/ core/ config/

lint-frontend:
	$(FRONTEND) npm run lint

format: ## Auto-format code
	$(BACKEND) black apps/ core/ config/
	$(BACKEND) ruff check --fix apps/ core/ config/
	$(FRONTEND) npm run format

# ─── AI worker ────────────────────────────────────────────────
worker: ## Start celery worker locally
	$(BACKEND) celery -A config worker -l info

beat: ## Start celery beat scheduler
	$(BACKEND) celery -A config beat -l info

# ─── Database utilities ──────────────────────────────────────
db-shell: ## Open psql
	$(DC) exec postgres psql -U $${POSTGRES_USER} -d $${POSTGRES_DB}

db-dump: ## Dump database to ./backups
	mkdir -p backups
	$(DC) exec postgres pg_dump -U $${POSTGRES_USER} $${POSTGRES_DB} \
		> backups/dump_$$(date +%Y%m%d_%H%M%S).sql

# ─── Cleanup ─────────────────────────────────────────────────
clean: ## Remove volumes (DESTRUCTIVE)
	$(DC) down -v
	@echo "✅ Volumes removed"

.PHONY: help up down restart logs ps migrate makemigrations superuser shell seed \
		collectstatic test test-backend test-frontend lint lint-backend lint-frontend \
		format worker beat db-shell db-dump clean
