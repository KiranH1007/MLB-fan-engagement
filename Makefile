.PHONY: help test lint run docker-build

help: ## Show available commands
	@grep -E '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-16s %s\n", $$1, $$2}'

test: ## Run recommendation API unit tests
	python -m unittest discover -s services/recommendation-api/tests -v

lint: ## Lint recommendation API with Ruff
	ruff check services/recommendation-api/src services/recommendation-api/tests

run: ## Start recommendation API locally
	python -m uvicorn recommendation_api.main:app --app-dir services/recommendation-api/src --reload --port 8080

docker-build: ## Build production container image
	docker build -t mlb-fan-connect-recommendation-api:1.0.0 services/recommendation-api
