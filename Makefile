COMPOSE ?= docker compose
BACKEND_PYTHON ?= python3

.PHONY: help backend-install backend-dev backend-test frontend-install frontend-dev compose-up compose-down alembic-upgrade check

help:
	@printf "Available targets:\n"
	@printf "  backend-install  Install backend package in editable mode\n"
	@printf "  backend-dev      Run FastAPI locally\n"
	@printf "  backend-test     Run backend tests\n"
	@printf "  frontend-install Install frontend dependencies\n"
	@printf "  frontend-dev     Run Next.js locally\n"
	@printf "  compose-up       Start local docker services\n"
	@printf "  compose-down     Stop local docker services\n"
	@printf "  alembic-upgrade  Apply latest migrations\n"
	@printf "  check            Run Python compile checks\n"

backend-install:
	cd backend && $(BACKEND_PYTHON) -m pip install -e .[dev]

backend-dev:
	cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

backend-test:
	cd backend && pytest

frontend-install:
	cd frontend && npm install

frontend-dev:
	cd frontend && npm run dev

compose-up:
	$(COMPOSE) up --build

compose-down:
	$(COMPOSE) down

alembic-upgrade:
	cd backend && alembic upgrade head

check:
	python3 -m compileall backend
