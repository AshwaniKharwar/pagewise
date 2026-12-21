.PHONY: setup migrate test dev worker lint
setup:
	cd backend && uv sync --locked
	cd frontend && npm ci && npm run db:generate
migrate:
	cd backend && uv run alembic upgrade head
test:
	cd backend && BOTWEB_DATABASE=postgresql+psycopg:///botweb_test uv run alembic upgrade head && uv run pytest -q
dev:
	@trap 'kill $$api 2>/dev/null || true' EXIT; (cd backend && exec uv run uvicorn app.main:app --reload) & api=$$!; cd frontend && npm run dev
worker:
	cd backend && uv run python -m app.worker
lint:
	cd backend && uv run ruff check && uv run pyright
	cd frontend && npm run lint && npx tsc --noEmit
