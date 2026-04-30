COMPOSE ?= docker compose
BACKEND_PYTHON ?= python3

.PHONY: help backend-install backend-dev backend-test frontend-install frontend-dev frontend-build compose-up compose-down alembic-upgrade check backup-db restore-db backup-storage restore-storage sync-sources seed-calendar backfill-universe backfill-prices backfill-documents bootstrap-foundations bootstrap-aliases build-sonatel-seed load-financial-reference report-coverage

help:
	@printf "Available targets:\n"
	@printf "  backend-install  Install backend package in editable mode\n"
	@printf "  backend-dev      Run FastAPI locally\n"
	@printf "  backend-test     Run backend tests\n"
	@printf "  frontend-install Install frontend dependencies\n"
	@printf "  frontend-dev     Run Next.js locally\n"
	@printf "  frontend-build   Build Next.js app\n"
	@printf "  compose-up       Start local docker services\n"
	@printf "  compose-down     Stop local docker services\n"
	@printf "  alembic-upgrade  Apply latest migrations\n"
	@printf "  check            Run Python compile checks\n"
	@printf "  sync-sources     Sync source registry into PostgreSQL\n"
	@printf "  seed-calendar    Seed market calendar from market_schedule_path\n"
	@printf "  bootstrap-foundations Sync sources and seed market calendar\n"
	@printf "  backfill-universe Backfill listed companies universe\n"
	@printf "  backfill-prices   Backfill 10-year daily prices for MVP universe\n"
	@printf "  backfill-documents Backfill documents for MVP universe and years\n"
	@printf "  bootstrap-aliases Generate and load alias records from the listed universe\n"
	@printf "  build-sonatel-seed Download the official Sonatel annual report and build seed JSONL files\n"
	@printf "  load-financial-reference Load seeded financial periods, lines, and dividends\n"
	@printf "  report-coverage  Generate a JSON coverage snapshot from PostgreSQL\n"
	@printf "  backup-db        Backup PostgreSQL database\n"
	@printf "  restore-db       Restore PostgreSQL database from BACKUP_FILE\n"
	@printf "  backup-storage   Backup raw storage\n"
	@printf "  restore-storage  Restore raw storage from BACKUP_FILE\n"

backend-install:
	cd backend && $(BACKEND_PYTHON) -m pip install -e .[dev,embeddings,ocr]

backend-dev:
	cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

backend-test:
	cd backend && pytest

frontend-install:
	cd frontend && npm install

frontend-dev:
	cd frontend && npm run dev

frontend-build:
	cd frontend && npm run build

compose-up:
	$(COMPOSE) up --build

compose-down:
	$(COMPOSE) down

alembic-upgrade:
	cd backend && alembic upgrade head

check:
	python3 -m compileall backend

sync-sources:
	$(BACKEND_PYTHON) ./scripts/backfill_sync_source_registry.py

seed-calendar:
	$(BACKEND_PYTHON) ./scripts/seed_market_calendar.py --start-year $${START_YEAR:-$$(date +%Y | awk '{print $$1-10}')} --end-year $${END_YEAR:-$$(date +%Y | awk '{print $$1+2}')}

bootstrap-foundations: sync-sources seed-calendar

backfill-universe:
	$(BACKEND_PYTHON) ./scripts/backfill_universe.py

backfill-prices:
	$(BACKEND_PYTHON) ./scripts/backfill_prices.py $${ARGS}

backfill-documents:
	$(BACKEND_PYTHON) ./scripts/backfill_documents.py $${ARGS}

bootstrap-aliases:
	$(BACKEND_PYTHON) ./scripts/load_company_aliases.py $${ARGS}

build-sonatel-seed:
	$(BACKEND_PYTHON) ./scripts/build_sonatel_reference_seed.py $${ARGS}

load-financial-reference:
	$(BACKEND_PYTHON) ./scripts/load_financial_reference_data.py $${ARGS}

report-coverage:
	$(BACKEND_PYTHON) ./scripts/report_data_coverage.py $${ARGS}

backup-db:
	./scripts/backup_postgres.sh

restore-db:
	./scripts/restore_postgres.sh $(BACKUP_FILE)

backup-storage:
	./scripts/backup_storage.sh

restore-storage:
	./scripts/restore_storage.sh $(BACKUP_FILE)
