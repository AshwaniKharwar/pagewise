import os

os.environ.update(BOTWEB_TEST="1", BOTWEB_DATABASE="postgresql+psycopg:///botweb_test")
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://localhost:3000"
    ) as c:
        yield c
