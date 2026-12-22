import asyncio
from uuid import UUID

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile

from app.db import engine, one, query, required
from app.modules import bots, rag, scrape, storage
from app.modules.auth import limit, user

router = APIRouter(prefix="/api/knowledge")
cols = 'id,name,kind as type,content,status,created_at as "createdAt"'


async def save(bot, name, kind, content, key, defer):
    async with engine.begin() as c:
        row = await required(
            "insert into sources(bot_id,name,kind,content,object_key) values(:i,:n,:k,:t,:o) returning "
            + cols,
            c,
            i=bot,
            n=name,
            k=kind,
            t=content,
            o=key,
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
        return await save(botId, name, ext.upper(), "", key, defer)
    except Exception:
        if not await one("select id from sources where object_key=:k", k=key):
            await storage.remove(key)
        raise


@router.post("/url")
@router.post("/url/discover")
async def discover(body: dict, u=Depends(user)):
    await limit("scrape:" + str(u["id"]), 60)
    url = body.get("url", "")
    if not url.startswith(("https://", "http://")):
        url = "https://" + url
    return dict(urls=await scrape.page(url, True))


@router.post("/url/scrape-batch")
async def scrape_batch(body: dict, u=Depends(user)):
    await limit("scrape:" + str(u["id"]), 60)
    urls = body.get("urls", [])
    if not 1 <= len(urls) <= 50:
        raise HTTPException(400, "Select 1–50 pages")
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
    if not 1 <= len(sources) <= 50:
        raise HTTPException(400, "Invalid batch")
    unique = {s["content"]: s["name"] for s in sources if s.get("content")}
    saved = [
        await save(bot, name, "URL", text, None, defer) for text, name in unique.items()
    ]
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
                "update sources set version=version+1,status='PENDING',content=:t where id=:i and content<>:t and status in ('READY','FAILED') returning version",
                c,
                t=page["content"],
                i=refresh,
            )
            if updated:
                await rag.enqueue(c, refresh, updated["version"])
        return dict(success=True, queued=int(bool(updated)))
    async with engine.begin() as c:
        rows = await query(
            """update sources set version=version+1,status='PENDING' where bot_id=:i and
        (status='FAILED' or (status='READY' and exists(select 1 from chunks where source_id=sources.id and model<>:m))) returning id,version""",
            c,
            i=bot,
            m=rag.model(),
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
