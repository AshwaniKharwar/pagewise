.PHONY: setup migrate test dev worker lint
setup:
	@test -f backend/.env || (umask 077; printf "AUTH_SECRET=%s\nLOCAL_MAIL=1\nBROWSER_CHANNEL=chrome\n" "$$(openssl rand -hex 32)" > backend/.env)
	cd backend && uv sync --locked
	cd frontend && npm ci && npm run db:generate
migrate:
	cd backend && uv run alembic upgrade head
test:
	cd backend && BOTWEB_DATABASE=postgresql+psycopg:///botweb_test uv run alembic upgrade head && uv run pytest -q --cov=app --cov-fail-under=80
	cd frontend && node --test scripts/*.test.cjs
dev:
	@trap 'kill $$api 2>/dev/null || true' EXIT; (cd backend && exec uv run --env-file .env uvicorn app.main:app --reload --reload-dir app) & api=$$!; cd frontend && LOCAL_FASTAPI=1 npm run dev
worker:
	cd backend && uv run --env-file .env python -m app.worker
lint:
	cd backend && uv run ruff format --check && uv run ruff check && uv run pyright
	cd frontend && npm run lint && npx tsc --noEmit
