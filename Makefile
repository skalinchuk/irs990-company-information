.PHONY: help setup install dev build test lint format clean docker-up docker-down docker-build migrate

# Variables - paths relative to project root
BACKEND_VENV := backend/.venv
BACKEND_PYTHON := $(BACKEND_VENV)/bin/python
BACKEND_PIP := $(BACKEND_VENV)/bin/pip
# Activation script for use within backend directory
VENV_ACTIVATE := . .venv/bin/activate

# Default target
help:
	@echo "IRS 990 Company Information - Development Commands"
	@echo ""
	@echo "Usage: make <target>"
	@echo ""
	@echo "Setup & Installation:"
	@echo "  setup           Create virtual environments and install all dependencies"
	@echo "  setup-backend   Set up Python virtual environment and install backend deps"
	@echo "  setup-frontend  Install frontend dependencies"
	@echo "  setup-precommit Install pre-commit hooks"
	@echo ""
	@echo "Development (Docker - Recommended):"
	@echo "  dev-docker      Start full development environment with Docker"
	@echo "  dev-logs        View development logs"
	@echo "  dev-down        Stop development environment"
	@echo "  dev-restart     Restart development containers"
	@echo ""
	@echo "Development (Local):"
	@echo "  dev             Start development servers (requires local DB/Redis)"
	@echo "  dev-backend     Start backend server only"
	@echo "  dev-frontend    Start frontend server only"
	@echo ""
	@echo "Code Quality:"
	@echo "  lint            Run all linters"
	@echo "  format          Format all code"
	@echo "  type-check      Run type checkers"
	@echo "  test            Run all tests"
	@echo ""
	@echo "Database Migrations:"
	@echo "  migrate         Run migrations (in Docker)"
	@echo "  migrate-local   Run migrations locally"
	@echo "  migrate-create  Create a new migration (usage: make migrate-create name=<name>)"
	@echo ""
	@echo "Production:"
	@echo "  docker-build    Build production Docker images"
	@echo "  docker-up       Start production Docker services"
	@echo "  docker-down     Stop production Docker services"
	@echo ""
	@echo "Cleanup:"
	@echo "  clean           Clean build artifacts and caches"
	@echo "  clean-all       Clean everything including node_modules and venv"

# =============================================================================
# Setup & Installation
# =============================================================================

setup: setup-backend setup-frontend setup-precommit
	@echo ""
	@echo "✅ Setup complete!"
	@echo ""
	@echo "For Docker development (recommended):"
	@echo "  make dev-docker"
	@echo ""
	@echo "For local development:"
	@echo "  make dev"

setup-backend:
	@echo "Setting up Python virtual environment..."
	cd backend && python3 -m venv .venv
	$(BACKEND_PIP) install --upgrade pip
	$(BACKEND_PIP) install -r backend/requirements.txt
	@echo "✅ Backend setup complete"

setup-frontend:
	@echo "Installing frontend dependencies..."
	cd frontend && npm install
	@echo "✅ Frontend setup complete"

setup-precommit:
	@echo "Installing pre-commit hooks..."
	$(BACKEND_PIP) install pre-commit
	$(BACKEND_VENV)/bin/pre-commit install
	@echo "✅ Pre-commit hooks installed"

# =============================================================================
# Development with Docker (Recommended)
# =============================================================================

dev-docker:
	docker compose -f docker-compose.dev.yml up -d --build
	@echo ""
	@echo "✅ Development environment started!"
	@echo ""
	@echo "  Frontend:  http://localhost"
	@echo "  API Docs:  http://localhost/api/docs"
	@echo "  Admin:     http://localhost/admin"
	@echo ""
	@echo "Run 'make dev-logs' to view logs"

dev-logs:
	docker compose -f docker-compose.dev.yml logs -f

dev-down:
	docker compose -f docker-compose.dev.yml down

dev-restart:
	docker compose -f docker-compose.dev.yml restart

dev-shell:
	docker compose -f docker-compose.dev.yml exec backend sh

# =============================================================================
# Local Development (requires local PostgreSQL and Redis)
# =============================================================================

dev:
	@echo "Starting development servers..."
	@echo "Make sure PostgreSQL and Redis are running locally"
	@echo "Backend: http://localhost:8000"
	@echo "Frontend: http://localhost:5173"
	@$(MAKE) -j2 dev-backend dev-frontend

dev-backend:
	cd backend && $(VENV_ACTIVATE) && uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

# =============================================================================
# Code Quality
# =============================================================================

lint: lint-backend lint-frontend
	@echo "✅ All linters passed"

lint-backend:
	@echo "Running backend linters..."
	cd backend && $(VENV_ACTIVATE) && ruff check app/
	cd backend && $(VENV_ACTIVATE) && mypy app/ --ignore-missing-imports

lint-frontend:
	@echo "Running frontend linters..."
	cd frontend && npm run lint

format: format-backend format-frontend
	@echo "✅ All code formatted"

format-backend:
	@echo "Formatting backend code..."
	cd backend && $(VENV_ACTIVATE) && black app/ tests/
	cd backend && $(VENV_ACTIVATE) && ruff check --fix app/ tests/

format-frontend:
	@echo "Formatting frontend code..."
	cd frontend && npm run format

type-check: type-check-backend type-check-frontend
	@echo "✅ Type checking passed"

type-check-backend:
	cd backend && $(VENV_ACTIVATE) && mypy app/ --ignore-missing-imports

type-check-frontend:
	cd frontend && npm run type-check

# =============================================================================
# Testing
# =============================================================================

test: test-backend test-frontend
	@echo "✅ All tests passed"

test-backend:
	@echo "Running backend tests..."
	cd backend && $(VENV_ACTIVATE) && pytest -v

test-frontend:
	@echo "Running frontend checks..."
	cd frontend && npm run type-check
	cd frontend && npm run lint

# =============================================================================
# Database Migrations
# =============================================================================

# Run migrations in Docker (recommended)
migrate:
	docker compose -f docker-compose.dev.yml exec backend alembic upgrade head

migrate-create:
	@if [ -z "$(name)" ]; then \
		echo "Error: Please provide a migration name."; \
		echo "Usage: make migrate-create name=<migration_name>"; \
		exit 1; \
	fi
	docker compose -f docker-compose.dev.yml exec backend alembic revision --autogenerate -m "$(name)"

migrate-down:
	docker compose -f docker-compose.dev.yml exec backend alembic downgrade -1

migrate-history:
	docker compose -f docker-compose.dev.yml exec backend alembic history --verbose

# Run migrations locally (requires DATABASE_URL_SYNC env var)
migrate-local:
	cd backend && $(VENV_ACTIVATE) && alembic upgrade head

migrate-local-create:
	@if [ -z "$(name)" ]; then \
		echo "Error: Please provide a migration name."; \
		echo "Usage: make migrate-local-create name=<migration_name>"; \
		exit 1; \
	fi
	cd backend && $(VENV_ACTIVATE) && alembic revision --autogenerate -m "$(name)"

# =============================================================================
# Production Docker
# =============================================================================

docker-build:
	docker compose build

docker-up:
	docker compose up -d

docker-down:
	docker compose down

docker-logs:
	docker compose logs -f

# =============================================================================
# Cleanup
# =============================================================================

clean:
	@echo "Cleaning build artifacts..."
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name dist -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "✅ Cleaned"

clean-all: clean
	@echo "Cleaning all dependencies..."
	rm -rf backend/.venv
	rm -rf frontend/node_modules
	@echo "✅ All cleaned"

db-reset:
	docker compose down -v
	docker compose -f docker-compose.dev.yml down -v
	@echo "Database volumes removed. Run 'make dev-docker' to recreate."
