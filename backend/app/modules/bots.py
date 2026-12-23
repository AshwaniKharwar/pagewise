import re
import secrets
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.db import engine, one, query, required
from app.modules import plans, storage
from app.modules.auth import audit, user

router = APIRouter(prefix="/api/bots")
LEGACY_DEMO_SLUG = "bot-web-ai"


def view(b):
    return {
        **b["settings"],
        "id": b["id"],
        "userId": b["user_id"],
        "active": b["active"],
        "preferred": b["preferred"],
        "botName": b["bot_name"],
        "widgetApiKey": b["widget_key"],
        "createdAt": b["created_at"],
        "updatedAt": b["updated_at"],
    }


@router.get("")
async def listing(u=Depends(user)):
    return [
        await detail(b)
        for b in await query(
            "select * from bots where user_id=:u order by created_at desc", u=u["id"]
        )
    ]


defaults = dict(
    name="",
    description=None,
    systemPrompt="Answer users politely and help them understand our services.",
    defaultLanguage="English",
    mode="CHAT",
    widgetPosition="BOTTOM_RIGHT",
    allowedOrigin=None,
    logo=None,
    themeColor="#2563eb",
    logoBgColor="#ffffff",
    widgetLogo=None,
    widgetLogoBgColor="#2678FF",
    welcomeTitle=None,
    welcomeSubtitle=None,
    quickQuestions=None,
    teaserMessage=None,
    teaserDelay=5,
    fallbackContacts=[],
    humanChatEnabled=False,
)


def slug(value):
    if not isinstance(value, str) or not re.fullmatch("[a-zA-Z0-9-]{3,100}", value):
        raise HTTPException(400, "Invalid bot name")
    return value.lower()


def writable_slug(value):
    name = slug(value)
    if name == LEGACY_DEMO_SLUG:
        raise HTTPException(409, "Bot name already taken")
    return name


async def owned(id, u, admin=False):
    b = await one(
        "select * from bots where id=:i and (user_id=:u or :admin)",
        i=id,
        u=u["id"],
        admin=admin and u["role"] != "USER",
    )
    if not b:
        raise HTTPException(404, "Bot not found")
    return b


async def detail(b):
    counts = await required(
        'select (select count(*) from conversations where bot_id=:i) as conversations,(select count(*) from visitors where bot_id=:i) as visitors,(select count(*) from sources where bot_id=:i) as "knowledgeSources"',
        i=b["id"],
    )
    return dict(**view(b), _count=counts)


@router.get("/check-name/{name}")
async def check(name: str, excludeBotId: UUID | None = None):
    name = slug(name)
    if name == LEGACY_DEMO_SLUG:
        return {"available": False}
    return dict(
        available=not await one(
            "select id from bots where bot_name=:n and id is distinct from cast(:e as uuid)",
            n=name,
            e=excludeBotId,
        )
    )


@router.get("/api-keys")
async def keys(u=Depends(user)):
    return [
        {
            k: b.get(k)
            for k in ("id", "name", "botName", "widgetApiKey", "createdAt", "updatedAt")
        }
        for b in await listing(u)
    ]


@router.post("", status_code=201)
async def create(body: dict, u=Depends(user)):
    name = writable_slug(body.get("botName"))
    if not body.get("name"):
        raise HTTPException(400, "Name required")
    async with engine.begin() as c:
        await one("select id from users where id=:i for update", c, i=u["id"])
        if await one("select id from bots where bot_name=:n", c, n=name):
            raise HTTPException(409, "Bot name already taken")
        plan, _ = await plans.allowance(u["id"], c)
        if (await required("select count(*) from bots where user_id=:u", c, u=u["id"]))[
            "count"
        ] >= plans.plans[plan][0]:
            raise HTTPException(403, "Bot limit reached")
        b = await one(
            "insert into bots(user_id,bot_name,widget_key,settings) values(:u,:n,:k,:s) on conflict do nothing returning *",
            c,
            u=u["id"],
            n=name,
            k=secrets.token_urlsafe(32),
            s={k: body.get(k, v) for k, v in defaults.items()},
        )
        if not b:
            raise HTTPException(409, "Name taken")
        return view(b)


@router.get("/{id}")
async def get(id: UUID, u=Depends(user)):
    out = await detail(await owned(id, u, True))
    out["knowledgeSources"] = await query(
        'select id,name,content,kind as type,created_at as "createdAt",status from sources where bot_id=:i',
        i=id,
    )
    return out


@router.put("/{id}")
async def update(id: UUID, body: dict, u=Depends(user)):
    b = await owned(id, u, True)
    name = writable_slug(body.get("botName", b["bot_name"]))
    if await one("select id from bots where bot_name=:n and id<>:i", n=name, i=id):
        raise HTTPException(409, "Name taken")
    return view(
        await required(
            "update bots set bot_name=:n,settings=settings || :s, updated_at=now() where id=:i returning *",
            n=name,
            s={k: v for k, v in body.items() if k in defaults},
            i=id,
        )
    )


@router.post("/{id}/api-key/regenerate")
async def rotate(id: UUID, u=Depends(user)):
    await owned(id, u)
    await audit("rotate", u["id"], id)
    return view(
        await required(
            "update bots set widget_key=:k,updated_at=now() where id=:i returning *",
            k=secrets.token_urlsafe(32),
            i=id,
        )
    )


@router.delete("/{id}")
async def delete(id: UUID, u=Depends(user)):
    b = await owned(id, u)
    async with engine.begin() as c:
        files = await query(
            "update objects set deleting=true where key in (select object_key from sources where bot_id=:i) returning key",
            c,
            i=id,
        )
        await query("delete from bots where id=:i", c, i=id)
    await plans.reconcile(u["id"])
    for f in files:
        await storage.remove(f["key"])
    for field in ("logo", "widgetLogo"):
        url = b["settings"].get(field) or ""
        if url.startswith(storage.base() + "/widget-logos/" + str(u["id"]) + "/"):
            await storage.remove(url[len(storage.base()) + 1 :])
    return {"success": True}
