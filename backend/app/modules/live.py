import asyncio
from contextlib import suppress
from pathlib import Path

import psycopg
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse

from app.db import engine, one, query, required, url
from app.modules import auth, chat, plans, rag

router = APIRouter(prefix="/api")
waiters = set()


async def listener():
    while True:
        try:
            async with await psycopg.AsyncConnection.connect(
                url.replace("+psycopg", ""), autocommit=True
            ) as conn:
                await conn.execute("LISTEN live_events")
                async for _notice in conn.notifies():
                    for event in waiters.copy():
                        event.set()
        except psycopg.Error:
            await asyncio.sleep(1)


@router.get("/widget/widget.js")
def script():
    return FileResponse(
        Path(__file__).resolve().parents[3] / "frontend/public/widget.js",
        media_type="application/javascript",
    )


@router.get("/widget/config/{name}")
async def config(name: str, request: Request):
    b = await chat.find(request, dict(botName=name))
    plan, _ = await plans.allowance(b["user_id"])
    count = await required("select count(*) from sources where bot_id=:i", i=b["id"])
    alias = await one("select slug from bot_aliases where bot_id=:i", i=b["id"])
    return {
        **{
            k: v
            for k, v in b["settings"].items()
            if k not in ("systemPrompt", "allowedOrigin")
        },
        "id": b["id"],
        "botName": b["bot_name"],
        "widgetApiKey": b["widget_key"],
        "knowledgeSourcesCount": count["count"],
        "showBranding": plan == "FREE",
        "liveChatAvailable": plan == "PRO" and b["settings"].get("humanChatEnabled"),
        **({"storageSlug": alias["slug"]} if alias else {}),
    }


@router.get("/live/owner-token")
async def owner_tokens(u=Depends(auth.user)):
    return {
        "bots": [
            dict(
                botId=b["id"],
                botName=b["bot_name"],
                name=b["settings"]["name"],
                humanChatEnabled=b["settings"]["humanChatEnabled"],
                token=chat.ticket(b, u["sid"]),
            )
            for b in await query("select * from bots where user_id=:i", i=u["id"])
        ]
    }


room_sql = """select r.id,r.bot_id as "botId",b.bot_name as "botName",r.visitor_id as "visitorId",r.visitor_name as "visitorName",r.session_id as "sessionId",r.status,r.expires as "expiresAt",r.joined as "ownerJoinedAt",r.ended as "endedBy",r.closed as "closedAt",r.created as "createdAt",r.updated as "updatedAt" from rooms r join bots b on b.id=r.bot_id """
msg_cols = 'id,room_id as "roomId",sender,content,created_at as "createdAt"'


async def emit(c, record, kind, **data):
    # Allocate event IDs in commit order within each bot, including concurrent rooms.
    await query(
        "select pg_advisory_xact_lock(hashtextextended(:bot,0))",
        c,
        bot=str(record["botId"]),
    )
    await query(
        "insert into events(bot_id,room_id,payload) values(:b,:i,:p)",
        c,
        b=record["botId"],
        i=record["id"],
        p=jsonable_encoder(dict(type=kind, roomId=record["id"], **data)),
    )
    await query("select pg_notify('live_events','')", c)


async def expire():
    async with engine.begin() as c:
        rows = await query(
            """update rooms set status='EXPIRED',closed=now(),ended='TIMEOUT',updated=now()
        where status='WAITING' and expires<=now() returning id,bot_id""",
            c,
        )
        for row in sorted(rows, key=lambda r: r["bot_id"]):
            await emit(
                c,
                await room_by(row["id"], c),
                "expired",
                reason="No agent joined in time.",
            )


async def deadlines():
    while True:
        try:
            await expire()
        except Exception:
            import logging

            logging.exception("Room deadline check failed")
        await asyncio.sleep(1)


async def room_by(id, c=None):
    r = await one(room_sql + " where r.id=:i", c, i=id)
    if not r:
        raise HTTPException(404, "Unknown room")
    return r


async def messages(id):
    return await query(
        "select " + msg_cols + " from messages where room_id=:i order by created_at,id",
        i=id,
    )


@router.post("/live/rooms", status_code=201)
async def create(body: dict, request: Request):
    b = await chat.find(request, body)
    plan, _ = await plans.allowance(b["user_id"])
    if plan != "PRO" or not b["settings"].get("humanChatEnabled"):
        raise HTTPException(403, "Pro plan required")
    vid = body.get("visitorId")
    if vid:
        chat.validate(b, vid, request.headers.get("x-visitor-credential"))
    elif request.headers.get("origin") != auth.origin:
        raise HTTPException(403, "Register first")
    v = await one(
        "select profile from visitors where id=:i and bot_id=:b", i=vid, b=b["id"]
    )
    async with engine.begin() as c:
        await required("select id from bots where id=:i for update", c, i=b["id"])
        previous = await query(
            "update rooms set status='EXPIRED',ended='SYSTEM',closed=now(),updated=now() where bot_id=:b and status in ('WAITING','ACTIVE') and visitor_id is not distinct from cast(:v as uuid) and (visitor_id is not null or session_id=:s) returning id",
            c,
            b=b["id"],
            v=vid,
            s=body.get("sessionId"),
        )
        for prior in previous:
            await emit(c, await room_by(prior["id"], c), "expired", reason="superseded")
        row = await required(
            "insert into rooms(bot_id,visitor_id,session_id,visitor_name) values(:b,:v,:s,:n) returning id",
            c,
            b=b["id"],
            v=vid,
            s=body.get("sessionId"),
            n=(v and v["profile"].get("name")) or "Visitor",
        )
        r = await room_by(row["id"], c)
        await emit(c, r, "request", room=r)
    return dict(**r, credential=chat.ticket(b, r["id"]))


@router.get("/live/rooms")
async def rooms(status: str = "ALL", u=Depends(auth.user)):
    await expire()
    return await query(
        room_sql
        + " where b.user_id=:i and (r.status=:s or :s='ALL') order by updated desc",
        i=u["id"],
        s=status,
    )


async def authorize(req, r):
    b = await one("select * from bots where id=:b and active", b=r["botId"])
    if not b:
        raise HTTPException(403, "Unavailable")
    origin = req.headers.get("origin")
    if not origin and req.headers.get("sec-fetch-site") == "same-origin":
        origin = auth.origin
    chat.check_origin(b, origin)
    cred = req.headers.get("x-room-credential")
    if cred:
        chat.validate(b, r["id"], cred)
    elif req.headers.get("x-visitor-credential") and r["visitorId"]:
        chat.validate(b, r["visitorId"], req.headers["x-visitor-credential"])
    else:
        u = await auth.user(req)
        if u["id"] != b["user_id"]:
            raise HTTPException(403, "Forbidden")
        return "OWNER"
    return "VISITOR"


@router.get("/live/rooms/{id}")
async def read(id: str, request: Request):
    await expire()
    r = await room_by(id)
    role = await authorize(request, r)
    extra = {}
    if role == "VISITOR" and r["status"] in ("ACTIVE", "WAITING"):
        bot = await required("select id,widget_key from bots where id=:i", i=r["botId"])
        extra["credential"] = chat.ticket(bot, id)
    typing = await one(
        "select coalesce(owner_typing>now(),false) as owner, coalesce(visitor_typing>now(),false) as visitor from rooms where id=:i",
        i=id,
    )
    return dict(room=r, messages=await messages(id), typing=typing, **extra)


async def action(id, kind, role, p):
    if kind in ("accept", "suggest") and role != "OWNER":
        raise HTTPException(403, "Owner only")
    await expire()
    if kind == "suggest":
        r = await room_by(id)
        recent = await messages(id)
        q = next(
            (m["content"] for m in reversed(recent) if m["sender"] == "VISITOR"), ""
        )
        if not q:
            raise HTTPException(400, "No question")
        ctx = await rag.retrieve(r["botId"], q)
        b = await one("select * from bots where id=:i", i=r["botId"])
        return dict(
            reply="".join([s async for s in chat.generate(b, q, ctx, "")])
            if ctx
            else "Please contact the team."
        )
    async with engine.begin() as c:
        await one("select id from rooms where id=:i for update", c, i=id)
        r = await room_by(id, c)
        if kind == "expire":
            if r["status"] in ("ACTIVE", "WAITING"):
                await query(
                    "update rooms set status='CLOSED',ended=:e,closed=now(),updated=now() where id=:i",
                    c,
                    i=id,
                    e=role,
                )
                await emit(c, r, "closed", reason=p.get("reason", "ended"))
            return dict(room=await room_by(id, c))
        if kind == "accept":
            if not await one(
                "update rooms set status='ACTIVE',joined=now(),updated=now() where id=:i and status='WAITING' and expires>now() returning id",
                c,
                i=id,
            ):
                raise HTTPException(409, "Not waiting")
            r = await room_by(id, c)
            await emit(c, r, "accepted", room=r)
            return r
        if r["status"] != "ACTIVE":
            raise HTTPException(409, "Inactive room")
        if kind == "typing":
            typing = bool(p.get("isTyping"))
            col = "owner_typing" if role == "OWNER" else "visitor_typing"
            await query(
                f"update rooms set {col}=case when :t then now()+interval '4 seconds' else null end where id=:i",
                c,
                i=id,
                t=typing,
            )
            await emit(c, r, "typing", sender=role, isTyping=typing)
            return dict(ok=True, sender=role, isTyping=typing)
        content = p.get("content", "").strip()
        if not content or len(content) > 5000:
            raise HTTPException(400, "Invalid message")
        msg = await one(
            "insert into messages(room_id,sender,content) values(:i,:s,:t) returning "
            + msg_cols,
            c,
            i=id,
            s=role,
            t=content,
        )
        await emit(c, r, "message", message=msg, room=r)
        return dict(message=msg)


def endpoint(kind):
    async def handler(id: str, request: Request, body: dict | None = None):
        if kind in ("accept", "suggest"):
            await auth.user(request)
        if kind == "messages" and not (body or {}).get("content"):
            raise HTTPException(400, "Message required")
        role = await authorize(request, await room_by(id))
        return await action(id, kind, role, body or {})

    return handler


for kind in ("accept", "expire", "messages", "suggest", "typing"):
    router.add_api_route(
        "/live/rooms/{id}/" + kind,
        endpoint(kind),
        methods=["POST"],
        status_code=201 if kind == "messages" else 200,
    )


@router.websocket("/live/ws")
async def socket(ws: WebSocket):
    await ws.accept()
    wake = asyncio.Event()
    waiters.add(wake)
    task = None
    try:
        hello = await asyncio.wait_for(ws.receive_json(), 10)
        b = await one("select * from bots where id=:b and active", b=hello.get("botId"))
        if not b or hello.get("type") != "hello":
            raise HTTPException(403)
        chat.check_origin(b, ws.headers.get("origin"))
        role = hello["role"].upper()
        rid = None
        if role == "OWNER":
            u = await auth.current(ws)
            if not u or u["id"] != b["user_id"]:
                raise HTTPException(403)
            chat.validate(b, u["sid"], hello.get("token"))
        elif role == "VISITOR":
            rid = hello["roomId"]
            chat.validate(b, rid, hello.get("credential"))
        else:
            raise HTTPException(403)
        latest = (
            await required(
                "select coalesce(max(id),0) as n from events where bot_id=:b", b=b["id"]
            )
        )["n"]
        cursor = hello.get("cursor", latest)
        if type(cursor) is not int or cursor < 0 or cursor > latest:
            raise HTTPException(400)
        await ws.send_json(
            dict(type="hello-ok", role=role.lower(), roomId=rid, cursor=cursor)
        )
        task = asyncio.create_task(ws.receive_json())
        wake.set()
        deadline = asyncio.get_running_loop().time() + 1750
        while asyncio.get_running_loop().time() < deadline:
            notice = asyncio.create_task(wake.wait())
            done, _ = await asyncio.wait(
                [task, notice], timeout=3, return_when=asyncio.FIRST_COMPLETED
            )
            notice.cancel()
            wake.clear()
            current_bot = await one(
                "select * from bots where id=:i and active", i=b["id"]
            )
            if not current_bot or current_bot["widget_key"] != b["widget_key"]:
                raise HTTPException(403)
            chat.check_origin(current_bot, ws.headers.get("origin"))
            if rid:
                chat.validate(current_bot, rid, hello.get("credential"))
            if role == "OWNER" and not await auth.current(ws):
                raise HTTPException(403)
            if task in done:
                p = task.result()
                task = asyncio.create_task(ws.receive_json())
                i = p.get("roomId")
                r = await room_by(i)
                if r["botId"] != b["id"] or (rid and rid != i):
                    raise HTTPException(403)
                if p["type"] == "join-room":
                    for msg in await messages(i):
                        await ws.send_json(
                            jsonable_encoder(dict(type="message", message=msg))
                        )
                elif p["type"] in ("accept", "expire", "message", "typing"):
                    await action(i, p["type"], role, p)
            for row in await query(
                "select id,payload from events where id>:n and (payload->>'type'<>'typing' or created_at>now()-interval '4 seconds') and bot_id=:b and room_id=coalesce(cast(:r as uuid),room_id) order by id",
                n=cursor,
                b=b["id"],
                r=rid,
            ):
                cursor = row["id"]
                await ws.send_json({**row["payload"], "cursor": cursor})
        await ws.close(1000)
    except WebSocketDisconnect:
        pass
    except (KeyError, HTTPException, TimeoutError, ValueError):
        with suppress(WebSocketDisconnect):
            await ws.close(1008)
    finally:
        waiters.discard(wake)
        if task:
            task.cancel()
