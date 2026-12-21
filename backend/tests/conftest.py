import os

os.environ["AUTH_SECRET"] = "test" * 12

os.environ.update(BOTWEB_TEST="1", BOTWEB_DATABASE="postgresql+psycopg:///botweb_test")
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app, client=(os.urandom(8).hex(), 1234)),
        headers={"Origin": "http://localhost:3000"},
        base_url="http://localhost:3000",
    ) as c:
        yield c
