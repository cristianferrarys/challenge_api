.DEFAULT_GOAL := help

COMPOSE := docker compose
PYTHON := python

.PHONY: help setup build up down restart ps logs \
        migrate migrate-test seed test test-local \
        coverage clean

# ==========================================
# Help
# ==========================================

help: ## Mostrar comandos disponibles
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'

# ==========================================
# Setup
# ==========================================

setup: ## Crear archivos de entorno si no existen
	@test -f .env || cp .env.example .env
	@test -f .env.test || cp .env.test.example .env.test
	@echo "Environment files ready"

# ==========================================
# Docker
# ==========================================

build: ## Construir imagen de la aplicacion
	$(COMPOSE) build api

up: ## Levantar la aplicacion
	$(COMPOSE) up -d

down: ## Detener servicios conservando los datos
	$(COMPOSE) down

restart: ## Reiniciar la aplicacion
	$(COMPOSE) restart api

ps: ## Mostrar estado de los contenedores
	$(COMPOSE) ps -a

logs: ## Mostrar logs de la aplicacion
	$(COMPOSE) logs -f api

# ==========================================
# Database
# ==========================================

migrate: ## Aplicar migraciones de desarrollo
	$(COMPOSE) run --rm migrate

migrate-test: ## Aplicar migraciones de testing
	$(COMPOSE) run --rm migrate-test

seed: ## Generar datos de demostracion
	$(COMPOSE) run --rm seed

# ==========================================
# Testing
# ==========================================

test: ## Construir y ejecutar tests en Docker
	$(COMPOSE) build migrate-test tests
	$(COMPOSE) run --rm migrate-test
	$(COMPOSE) run --rm tests

test-local: ## Ejecutar tests localmente
	APP_ENV=testing $(PYTHON) -m alembic upgrade head
	$(PYTHON) -m pytest

coverage: ## Abrir reporte local de cobertura
	xdg-open htmlcov/index.html

# ==========================================
# Cleanup
# ==========================================

clean: ## Eliminar archivos temporales locales
	rm -rf .pytest_cache .ruff_cache htmlcov
	rm -f .coverage coverage.xml
	find app tests -type d -name __pycache__ -prune -exec rm -rf {} +

# ==========================================
# Code Quality
# ==========================================

lint: ## Analizar calidad del codigo
	$(PYTHON) -m ruff check .

lint-fix: ## Corregir errores automaticamente
	$(PYTHON) -m ruff check . --fix

format: ## Formatear codigo Python
	$(PYTHON) -m ruff format .

format-check: ## Verificar formato sin modificar archivos
	$(PYTHON) -m ruff format --check .

quality: lint format-check ## Verificar calidad y formato