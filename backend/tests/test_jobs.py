import pytest
from fastapi import HTTPException

from app.db import one, query
from app.modules import rag, scrape


async def vectors(texts, bot=None):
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


async def test_batch_and_search(client, bot, monkeypatch):
    async def fetch(url):
        if url.endswith(".xml"):
            return b"<urlset><url><loc>https://shop.example/prices</loc></url></urlset>"
        return b'<html><title>Shop</title><body><a href="/help">Help</a><article>Contact support for refund terms.</article></body></html>'

    monkeypatch.setattr(scrape, "fetch", fetch)
    monkeypatch.setattr(rag, "embed", vectors)
    url = "/api/knowledge/"
    assert (
        len(
            (
                await client.post(url + "url/discover", json={"url": "shop.example"})
            ).json()["urls"]
        )
        == 3
    )
    r = await client.post(
        url + "url/scrape-batch", json={"urls": ["https://shop.example/help"]}
    )
    assert "refund" in r.json()["results"][0]["content"]
    source = dict(name="Terms", content="contact support for refund terms")
    p = dict(botId=bot["id"])
    batch = await client.post(
        url + "url/save-batch", json=dict(**p, sources=[source, source])
    )
    assert batch.json()["deduplicatedCount"] == 1
    assert (await client.get(url + "status", params=p)).json()["sources"][0][
        "status"
    ] == "READY"
    assert await rag.retrieve(bot["id"], "contact support") == [source["content"]]
    assert await rag.retrieve("00000000-0000-0000-0000-000000000000", "refund") == []
    assert (await client.post(url + "sync", json=p)).json()["queued"] == 0
    monkeypatch.setenv("EMBEDDING_MODEL", "changed")
    assert (await client.post(url + "sync", json=p)).json()["queued"] == 1
    assert (await client.post(url + "clear", json=p)).json()["deletedCount"] == 1


async def test_failure(client, bot, monkeypatch):
    async def failure(*a):
        raise RuntimeError()

    monkeypatch.setattr(rag, "embed", failure)
    for ext in ("csv", "txt"):
        p = {"botId": bot["id"]}
        sid = (
            await client.post(
                "/api/knowledge/upload", data=p, files={"file": ("data." + ext, b"row")}
            )
        ).json()["id"]
        for expected in ("RETRYING", "RETRYING", "FAILED"):
            assert (await one("select status from sources where id=:i", i=sid))[
                "status"
            ] == expected
            await query("update jobs set due=now() where source_id=:i", i=sid)
            await rag.process(sid)
        assert (await client.post("/api/knowledge/sync", json=p)).json()["queued"] == 1
        monkeypatch.setattr(rag, "embed", vectors)
        await rag.process(sid)
        assert (await one("select status from sources where id=:i", i=sid))[
            "status"
        ] == "READY"
        monkeypatch.setattr(rag, "embed", failure)


def test_office():
    from io import BytesIO

    from docx import Document
    from pypdf import PdfWriter

    doc = Document()
    doc.add_paragraph("Text")
    buf = BytesIO()
    doc.save(buf)
    assert rag.extract("DOCX", buf.getvalue()) == "Text"
    pdf = PdfWriter()
    pdf.add_blank_page(width=300, height=300)
    buf = BytesIO()
    pdf.write(buf)
    assert rag.extract("PDF", buf.getvalue()) == ""


async def test_scraper_http(monkeypatch):
    import httpx

    async def response(request):
        assert request.url.host == "8.8.8.8"
        if request.url.path == "/redirect":
            return httpx.Response(302, headers={"Location": "http://127.0.0.1"})
        return httpx.Response(200, content=b"Sample")

    cls = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: cls(transport=httpx.MockTransport(response), **kw),
    )
    assert await scrape.fetch("https://8.8.8.8/") == b"Sample"
    with pytest.raises(HTTPException):
        await scrape.fetch("https://8.8.8.8/redirect")
    with pytest.raises(HTTPException):
        await scrape.fetch("file:///etc/")


async def test_manual_refresh(client, bot, monkeypatch):
    monkeypatch.setattr(rag, "embed", vectors)

    async def mock_page(*a):
        return {"content": "revision 2"}

    monkeypatch.setattr(scrape, "page", mock_page)
    p = dict(botId=bot["id"])
    saved = (
        await client.post(
            "/api/knowledge/url/save-batch",
            json={**p, "sources": [{"name": "https://example.com", "content": "old"}]},
        )
    ).json()
    sid = saved["saved"][0]["id"]
    p["refreshId"] = sid
    assert (await client.post("/api/knowledge/sync", json=p)).json()["queued"] == 1
    await rag.process(sid)
    assert (await client.post("/api/knowledge/sync", json=p)).json()["queued"] == 0
    assert (await one("select content from chunks where source_id=:i", i=sid))[
        "content"
    ] == "revision 2"


async def test_worker_iteration(monkeypatch):
    import asyncio

    from app import worker

    seen = []

    async def no_mail():
        seen.append("maintenance")

    async def no_job():
        seen.append("claimed")

    async def no_files(*a):
        return []

    async def stop(*a):
        raise asyncio.CancelledError

    monkeypatch.setattr(worker, "query", no_files)
    monkeypatch.setattr(worker, "maintain", no_mail)
    monkeypatch.setattr(worker.rag, "process", no_job)
    monkeypatch.setattr(worker.asyncio, "sleep", stop)
    with pytest.raises(asyncio.CancelledError):
        await worker.run()
    assert seen == ["maintenance", "claimed"]
