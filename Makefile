.PHONY: setup migrate rename-local-databases test dev worker lint browser-test
setup:
	@test -f backend/.env || (umask 077; printf "AUTH_SECRET=%s\nLOCAL_MAIL=1\nBROWSER_CHANNEL=chrome\n" "$$(openssl rand -hex 32)" > backend/.env)
	cd backend && uv sync --locked
	cd frontend && npm ci
migrate:
	cd backend && uv run alembic upgrade head && uv run alembic current
rename-local-databases:
	psql -X --dbname=postgres --set=ON_ERROR_STOP=1 --file=backend/migrations/rename-local-databases.sql
test:
	cd backend && PAGEWISE_DATABASE=postgresql+psycopg:///pagewise_test PAGEWISE_TEST=1 uv run alembic upgrade head && uv run pytest -q --cov=app --cov-fail-under=80
	cd backend && for feature in auth billing plans; do uv run coverage report --fail-under=90 app/modules/$$feature.py || exit 1; done
	cmp backend/app/plans.json frontend/lib/plan-catalog.json
	cd frontend && npm test
dev:
	@trap 'kill $$api 2>/dev/null || true' EXIT; (cd backend && exec uv run --env-file .env uvicorn app.main:app --reload --reload-dir app) & api=$$!; cd frontend && npm run dev
worker:
	cd backend && uv run --env-file .env python -m app.worker
lint:
	cd backend && uv run ruff format --check && uv run ruff check && uv run pyright
	cd frontend && npm run lint && npx tsc --noEmit
browser-test:
	cd backend && uv run python tests/e2e/signup.py
