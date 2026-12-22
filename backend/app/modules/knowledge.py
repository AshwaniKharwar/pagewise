import asyncio
import hashlib
from uuid import UUID

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile

from app.db import engine, one, query, required
from app.modules import bots, plans, rag, scrape, storage
from app.modules.auth import limit, user

router = APIRouter(prefix="/api/knowledge")
cols = 'id,name,kind as type,content,status,created_at as "createdAt"'


async def save(bot, name, kind, content, key, defer, digest):
    async with engine.begin() as c:
        await required("select id from bots where id=:b for update", c, b=bot)
        existing = await one(
            "select "
            + cols
            + " from sources where bot_id=:b and kind=:k and digest=:d limit 1",
            c,
            b=bot,
            k=kind,
            d=digest,
        )
        if existing:
            return dict(**existing, duplicate=True)
        row = await required(
            "insert into sources(bot_id,name,kind,content,object_key,digest) values(:i,:n,:k,:t,:o,:d) returning "
            + cols,
            c,
            i=bot,
            n=name,
            k=kind,
            t=content,
            o=key,
            d=digest,
        )
        job = await rag.enqueue(c, row["id"], 1)
    if defer:
        return dict(**row, jobId=job["id"])
    await rag.process(row["id"])
    return await required("select " + cols + " from sources where id=:i", i=row["id"])


@router.post("/upload", status_code=201)
async def upload(
    file: UploadFile, botId: UUID = Form(), defer: bool = False, u=Depends(user)
):
    await bots.owned(botId, u)
    name = file.filename or ""
    ext = name.split(".")[-1].lower()
    if ext not in ("txt", "md", "pdf", "csv", "docx"):
        raise HTTPException(400, "Unsupported file")
    data = await file.read(20 * 1024 * 1024 + 1)
    if not data or len(data) > 20 * 1024 * 1024:
        raise HTTPException(400, "Empty or oversized document")
    key = await storage.put(u["id"], data, ext)
    try:
        source = await save(
            botId, name, ext.upper(), "", key, defer, hashlib.sha256(data).hexdigest()
        )
        if source.get("duplicate"):
            await storage.remove(key)
        return source
    except Exception:
        if not await one("select id from sources where object_key=:k", k=key):
            await storage.remove(key)
        raise


async def page_limit(u):
    plan, _ = await plans.allowance(u["id"])
    return plans.catalog(plan)["maxImportPages"]


@router.post("/url")
@router.post("/url/discover")
async def discover(body: dict, u=Depends(user)):
    await limit("scrape:" + str(u["id"]), 60)
    url = body.get("url", "")
    if not isinstance(url, str) or not url.strip():
        raise HTTPException(400, "Invalid URL")
    if not url.startswith(("https://", "http://")):
        url = "https://" + url
    urls = await scrape.page(url, True)
    if not isinstance(urls, list):
        raise HTTPException(502, "Discovery unavailable")
    return dict(urls=urls[: await page_limit(u)])


@router.post("/url/scrape-batch")
async def scrape_batch(body: dict, u=Depends(user)):
    await limit("scrape:" + str(u["id"]), 60)
    urls = body.get("urls", [])
    cap = await page_limit(u)
    if (
        not isinstance(urls, list)
        or not 1 <= len(urls) <= cap
        or any(not isinstance(url, str) for url in urls)
    ):
        raise HTTPException(400, f"Select 1–{cap} pages")
    sem = asyncio.Semaphore(4)

    async def read(url):
        async with sem:
            return await scrape.page(url)

    results = await asyncio.gather(*(read(url) for url in urls), return_exceptions=True)
    return dict(results=[r for r in results if isinstance(r, dict)])


@router.post("/url/save-batch", status_code=201)
async def batch(body: dict, defer: bool = False, u=Depends(user)):
    bot = body.get("botId")
    await bots.owned(bot, u)
    sources = body.get("sources", [])
    if (
        not isinstance(sources, list)
        or not 1 <= len(sources) <= await page_limit(u)
        or any(
            not isinstance(s, dict)
            or not isinstance(s.get("content"), str)
            or not isinstance(s.get("name"), str)
            or not s["name"].strip()
            or not s["content"].strip()
            for s in sources
        )
    ):
        raise HTTPException(400, "Invalid batch")
    unique = {s["content"]: s["name"] for s in sources if s.get("content")}
    saved = []
    for text, name in unique.items():
        row = await save(
            bot,
            name,
            "URL",
            text,
            None,
            defer,
            hashlib.sha256(text.encode()).hexdigest(),
        )
        if not row.get("duplicate"):
            saved.append(row)
    return dict(
        saved=saved,
        syncResults=[
            dict(sourceId=s["id"], status=s["status"], success=s["status"] == "READY")
            for s in saved
        ],
        deduplicatedCount=len(sources) - len(saved),
    )


@router.post("/sync")
@router.post("/import")
async def sync(body: dict, u=Depends(user)):
    bot = body.get("botId")
    await bots.owned(bot, u)
    refresh = body.get("refreshId")
    if refresh:
        source = await one(
            "select * from sources where id=:i and bot_id=:b and kind='URL'",
            i=refresh,
            b=bot,
        )
        if not source:
            raise HTTPException(404, "Unknown URL source")
        await limit("scrape:" + str(u["id"]), 60)
        page = await scrape.page(source["name"])
        if not isinstance(page, dict) or not page["content"]:
            raise HTTPException(400, "No content")
        async with engine.begin() as c:
            updated = await one(
                "update sources set version=version+1,status='PENDING',content=:t,digest=:d where id=:i and content<>:t and status in ('READY','FAILED') returning version",
                c,
                t=page["content"],
                d=hashlib.sha256(page["content"].encode()).hexdigest(),
                i=refresh,
            )
            if updated:
                await rag.enqueue(c, refresh, updated["version"])
        return dict(success=True, queued=int(bool(updated)))
    async with engine.begin() as c:
        rows = await query(
            """update sources set version=version+1,status='PENDING' where bot_id=:i and
        (status='FAILED' or (status='READY' and (pipeline is distinct from :pipeline or exists(select 1 from chunks where source_id=sources.id and model<>:m)))) returning id,version""",
            c,
            i=bot,
            m=rag.model(),
            pipeline=rag.PIPELINE,
        )
        for r in rows:
            await rag.enqueue(c, r["id"], r["version"])
    return dict(success=True, queued=len(rows))


@router.get("/status")
async def status(botId: UUID, u=Depends(user)):
    return dict(sources=await listing(botId, u))


@router.get("/{id}")
async def listing(id: UUID, u=Depends(user)):
    await bots.owned(id, u)
    return await query(
        "select " + cols + " from sources where bot_id=:i order by created_at desc",
        i=id,
    )


async def purge(bot, sid=None):
    async with engine.begin() as c:
        rows = await query(
            "delete from sources where bot_id=:b and id=coalesce(cast(:s as uuid),id) returning object_key",
            c,
            b=bot,
            s=sid,
        )
        for r in rows:
            await query(
                "update objects set deleting=true where key=:k", c, k=r["object_key"]
            )
    for r in rows:
        if r["object_key"]:
            await storage.remove(r["object_key"])
    return dict(success=True, deletedCount=len(rows))


@router.post("/clear")
async def clear(body: dict, u=Depends(user)):
    await bots.owned(body.get("botId"), u)
    return await purge(body["botId"])


@router.delete("/{id}")
async def remove(id: UUID, u=Depends(user)):
    r = await one("select bot_id from sources where id=:i", i=id)
    if not r:
        raise HTTPException(404, "Unknown source")
    await bots.owned(r["bot_id"], u)
    return await purge(r["bot_id"], id)
