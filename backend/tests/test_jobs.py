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


async def test_private_duplicate_and_delete_during_index(client, bot, monkeypatch):
    from app.modules import storage

    p = {"botId": bot["id"]}

    async def upload():
        return (
            await client.post(
                "/api/knowledge/upload?defer=true",
                data=p,
                files={"file": ("private.md", b"# Prices\nRs 99")},
            )
        ).json()

    first = await upload()
    sid = first["id"]
    assert (await upload())["id"] == sid
    obj = await one("select object_key from sources where id=:i", i=sid)
    key = obj["object_key"]
    assert (await client.get("/api/files/" + key)).status_code == 404
    assert len(list(storage.root.rglob("*.md"))) == 1

    async def deleting(texts, bot):
        assert (await client.delete("/api/knowledge/" + sid)).is_success
        return await vectors(texts)

    monkeypatch.setattr(rag, "embed", deleting)
    await rag.process(sid)
    assert not await one("select * from chunks where source_id=:i", i=sid)
    assert not await one("select * from objects where key=:k", k=key)
    assert not (storage.root / "private" / key).exists()


async def test_worker_restart_and_pipeline(client, bot, monkeypatch):
    import asyncio
    import sys

    monkeypatch.setattr(rag, "embed", vectors)
    p = {"botId": bot["id"]}
    sid = (
        await client.post(
            "/api/knowledge/upload?defer=true",
            data=p,
            files={"file": ("terms.md", b"# Returns\n30 days")},
        )
    ).json()["id"]
    proc = await asyncio.create_subprocess_exec(
        sys.executable,
        "-c",
        "import sys,asyncio,os;from app.modules.rag import claim;assert asyncio.run(claim(sys.argv[1]));os._exit(9)",
        sid,
    )
    assert await proc.wait() == 9
    assert not await rag.process(sid)
    await query("update jobs set due=now() where source_id=:i", i=sid)
    assert await rag.process(sid)
    assert (await one("select heading from chunks where source_id=:i", i=sid))[
        "heading"
    ] == "Returns"
    monkeypatch.setattr(rag, "PIPELINE", "new")
    assert (await client.post("/api/knowledge/sync", json=p)).json()["queued"] == 1

    async def invalid(*args):
        raise ValueError("Embedding dimension mismatch")

    monkeypatch.setattr(rag, "embed", invalid)
    await rag.process(sid)
    assert (
        await one("select status,active_version from sources where id=:i", i=sid)
    ) == dict(status="FAILED", active_version=1)
    assert len(await query("select * from chunks where source_id=:i", i=sid)) == 1


async def test_duplicate_reviewed_batch(client, bot):
    import asyncio

    async def submit():
        return (
            await client.post(
                "/api/knowledge/url/save-batch?defer=true",
                json={
                    "botId": bot["id"],
                    "sources": [dict(name="https://example.org", content="Content")],
                },
            )
        ).json()

    rows = await asyncio.gather(submit(), submit())
    assert sorted(row["deduplicatedCount"] for row in rows) == [0, 1]
    assert sum(len(row["saved"]) for row in rows) == 1


@pytest.mark.parametrize("ext", ["pdf", "docx", "txt", "md", "csv"])
async def test_file_index(client, bot, monkeypatch, ext):
    from io import BytesIO

    from docx import Document
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    buf = BytesIO()
    if ext == "pdf":
        writer = PdfWriter()
        page = writer.add_blank_page(300, 300)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
        stream = DecodedStreamObject()
        stream.set_data(b"BT /F1 12 Tf 20 250 Td (Refunds) Tj ET")
        page[NameObject("/Contents")] = stream
        writer.write(buf)
    elif ext == "docx":
        doc = Document()
        doc.add_paragraph("Refunds")
        doc.save(buf)
    else:
        buf.write(b"Refunds,30")
    monkeypatch.setattr(rag, "embed", vectors)
    res = await client.post(
        "/api/knowledge/upload",
        data={"botId": bot["id"]},
        files={"file": ("terms." + ext, buf.getvalue())},
    )
    assert res.status_code == 201 and res.json()["status"] == "READY"
    chunk = await one(
        "select content,page from chunks where source_id=:i", i=res.json()["id"]
    )
    assert "Refunds" in chunk["content"]
    if ext == "pdf":
        assert chunk["page"] == 1


async def test_superseded_lease(client, bot, monkeypatch):
    sid = (
        await client.post(
            "/api/knowledge/upload?defer=true",
            data={"botId": bot["id"]},
            files={"file": ("facts.txt", b"Only once")},
        )
    ).json()["id"]

    async def reclaim(texts, bot):
        await query("update jobs set due=now() where source_id=:i", i=sid)
        monkeypatch.setattr(rag, "embed", vectors)
        assert await rag.process(sid)
        return [[0.0, 1.0] + [0.0] * 1534]

    monkeypatch.setattr(rag, "embed", reclaim)
    assert await rag.process(sid)
    assert await query(
        "select (embedding::real[])[1] as first from chunks where source_id=:i", i=sid
    ) == [dict(first=1)]


async def test_import_plan_limit(client, bot, monkeypatch):
    from app.modules import plans

    monkeypatch.setitem(plans.catalog("FREE"), "maxImportPages", 1)
    pages = ["https://shop.example/a", "https://shop.example/b"]
    res = await client.post("/api/knowledge/url/scrape-batch", json={"urls": pages})
    assert res.status_code == 400
    res = await client.post(
        "/api/knowledge/url/save-batch",
        json={"botId": bot["id"], "sources": [dict(name=p, content=p) for p in pages]},
    )
    assert res.status_code == 400
