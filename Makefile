IMAGE    := ghcr.io/platypod/miam
VERSION  ?= latest
BUILDER  := platypod-multiarch
DEV_DB   := miam-dev-db

export DATABASE_URL       ?= postgresql://miam_app:dev@localhost:55432/miam
export DATABASE_OWNER_URL ?= postgresql://postgres:postgres@localhost:55432/miam
export SECRET_KEY         ?= development-only-development-only

.DEFAULT_GOAL := help
.PHONY: help install db test ui dev-api dev-ui check build

help:
	@grep -E '^[a-zA-Z_-]+:.*?##' $(MAKEFILE_LIST) \
	  | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

install:  ## Install Python and frontend dependencies
	uv venv --allow-existing --python 3.13 .venv
	uv pip install -r requirements-dev.txt
	cd frontend && npm ci

db:  ## Start the development PostgreSQL (port 55432)
	@docker start $(DEV_DB) 2>/dev/null || docker run -d --name $(DEV_DB) \
	  -p 127.0.0.1:55432:5432 -e POSTGRES_PASSWORD=postgres postgres:17-alpine
	@until docker exec $(DEV_DB) pg_isready -q -h 127.0.0.1; do sleep 1; done
	@docker exec $(DEV_DB) psql -qU postgres -tc "SELECT 1 FROM pg_database WHERE datname = 'miam'" | grep -q 1 \
	  || docker exec $(DEV_DB) psql -qU postgres -c "CREATE DATABASE miam" -c "CREATE ROLE miam_app LOGIN PASSWORD 'dev'"

test: db  ## Run the tests
	.venv/bin/pytest -q

ui:  ## Check, test and build the frontend
	cd frontend && npm test && npm run build

check: test ui  ## Everything CI checks

dev-api: db  ## Run the backend on :8080 with reload
	.venv/bin/uvicorn main:app --app-dir src --port 8080 --reload

dev-ui:  ## Run the frontend on :5173, using the backend on :8080
	cd frontend && npm run dev

build:  ## Build the ARM and Intel image and push it to GHCR
	docker buildx inspect $(BUILDER) >/dev/null 2>&1 || \
	  docker buildx create --name $(BUILDER) --driver docker-container --bootstrap
	docker buildx build --builder $(BUILDER) --platform linux/amd64,linux/arm64 \
	  --build-arg VERSION=$(VERSION) -t $(IMAGE):$(VERSION) -t $(IMAGE):latest --push .
