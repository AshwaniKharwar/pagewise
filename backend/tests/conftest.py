import os

os.environ["AUTH_SECRET"] = "test" * 12

os.environ.update(
    PAGEWISE_TEST="1", PAGEWISE_DATABASE="postgresql+psycopg:///pagewise_test"
)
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


@pytest.fixture
async def owner(client, monkeypatch, tmp_path):
    from fastapi import Response

    from app.db import one
    from app.modules import storage
    from app.modules.auth import login

    monkeypatch.setattr(storage, "root", tmp_path)
    u = await one(
        "insert into users(name,email) values('Test',:e) returning *",
        e=os.urandom(12).hex() + "@example.com",
    )
    res = Response()
    await login(u, "", res)
    client.cookies.set(
        "pagewise_session", res.headers["set-cookie"].split(";")[0].split("=")[1]
    )
    return u


@pytest.fixture
async def bot(client, owner):
    return (
        await client.post(
            "/api/bots", json=dict(name="Test", botName=os.urandom(8).hex())
        )
    ).json()
