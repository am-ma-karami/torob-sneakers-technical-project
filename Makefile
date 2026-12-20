PYTHON := .venv/bin/python
export PYTHONPATH := backend
.PHONY: setup migrate import backend frontend test test-backend test-frontend test-e2e lint build architecture secrets doctor doctor-db health eval-offline eval-offline-all eval-live check rates import-stores embeddings embeddings-status
.PHONY: dataset-quality verify-retrieval
verify-retrieval:
	HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 $(PYTHON) scripts/verify_retrieval.py --encoders
dataset-quality:
	$(PYTHON) -m app.services.dataset_quality
setup:
	@test -d .venv || python3 -m venv .venv
	$(PYTHON) -m pip install -r requirements.lock
	$(PYTHON) -m pip install --no-deps -e .
	npm --prefix frontend ci
migrate:
	.venv/bin/alembic upgrade head
import:
	$(PYTHON) -m app.importers.catalog
backend:
	.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --no-proxy-headers
frontend:
	npm --prefix frontend run dev
architecture:
	$(PYTHON) scripts/check_architecture.py
secrets:
	$(PYTHON) scripts/check_staged_secrets.py --worktree
doctor:
	$(PYTHON) scripts/doctor.py
doctor-db:
	$(PYTHON) scripts/doctor.py --database
health:
	$(PYTHON) -c 'import urllib.request; [print(urllib.request.urlopen("http://127.0.0.1:8000/api/" + p, timeout=5).read().decode()) for p in ("health", "ready")]'
lint:
	.venv/bin/ruff check backend scripts
	.venv/bin/mypy backend/app
	npm --prefix frontend run lint
	npm --prefix frontend run typecheck
test-backend:
	.venv/bin/pytest -q
test-frontend:
	npm --prefix frontend run test
test: test-backend test-frontend
# Deliberately separate: requires an isolated local running backend/frontend.
# @live cases are excluded by default in Playwright configuration.
test-e2e:
	npm --prefix frontend run test:e2e -- $(ARGS)
build:
	npm --prefix frontend run build
eval-offline:
	$(PYTHON) -m app.evaluations --profile regression --output .local/evals/contract.json
eval-offline-all:
	$(PYTHON) -m app.evaluations --profile all --output .local/evals/contract-all.json
eval-live:
	@echo 'Open http://127.0.0.1:5173/admin?section=evals and explicitly choose live mode and a call cap. No API called by this command.'
check: architecture secrets lint test build
rates:
	$(PYTHON) -m app.services.exchange_rates
import-stores:
	$(PYTHON) -m app.importers.store_links $(FILE)
embeddings:
	$(PYTHON) -m app.embeddings --apply $(ARGS)
embeddings-status:
	$(PYTHON) -m app.embeddings --status

.PHONY: refresh-store-prices
# Dry run by default; --apply is explicit. Raw reports stay in a new .local directory.
refresh-store-prices:
	$(PYTHON) -m app.importers.refresh_stores $(ARGS)

.PHONY: semantic-check semantic-export release-smoke
semantic-check:
	HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 $(PYTHON) scripts/doctor.py --semantic
semantic-export:
	HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 $(PYTHON) -m app.embeddings.runtime --export .local/semantic-runtime $(ARGS)
	$(PYTHON) scripts/prepare_model_export.py
# Read-only verified HTTPS checks, never login or model inference.
release-smoke:
	$(PYTHON) scripts/release_smoke.py $(ARGS)

.PHONY: db-start db-stop db-backup db-verify db-restore test-database-tools
db-start:
	docker compose -f compose.database.yaml up -d --wait db
db-stop:
	docker compose -f compose.database.yaml stop db
db-backup:
	$(PYTHON) scripts/database.py backup $(ARGS)
db-verify:
	$(PYTHON) scripts/database.py verify "$(BUNDLE)"
# Explicit private target file and --confirm-empty are required by the CLI.
db-restore:
	$(PYTHON) scripts/database.py restore "$(BUNDLE)" --target-env-file "$(TARGET_ENV)" --confirm-empty
test-database-tools:
	$(PYTHON) -m pytest -q scripts/tests/test_database.py

.PHONY: operations-run operations-status operations-install-macos eval-reference
operations-run:
	$(PYTHON) scripts/operations.py run
operations-status:
	$(PYTHON) scripts/operations.py status
operations-install-macos:
	$(PYTHON) scripts/operations.py install-macos $(ARGS)
eval-reference:
	$(PYTHON) scripts/eval_reference.py --check
