import pytest
from fastapi import HTTPException

from app.db import one, query
from app.modules import rag, scrape


async def vectors(texts):
    return [[1.0] + [0.0] * 1535 for _ in texts]


async def test_reclaim(client, bot, monkeypatch):
    monkeypatch.setattr(rag, "embed", vectors)
    res = await client.post(
        "/api/knowledge/upload?defer=true",
        data={"botId": bot["id"]},
        files={"file": ("hello.md", b"Hello world")},
    )
    sid = res.json()["id"]
    await rag.claim(sid)
    assert not await rag.claim(sid)
    await query("update jobs set due=now() where source_id=:i", i=sid)
    await rag.process(sid)
    assert len(await query("select * from chunks where source_id=:i", i=sid)) == 1
    assert not await rag.process(sid)
    await client.delete("/api/knowledge/" + sid)
    assert not await one("select * from chunks where source_id=:i", i=sid)


async def test_private():
    with pytest.raises(HTTPException):
        await scrape.fetch("http://127.0.0.1")
