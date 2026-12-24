from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field

from app.db import engine, one, query
from app.modules import auth, billing, bots, chat, plans

router = APIRouter(prefix="/api")


async def admin(request: Request):
    u = await auth.current(request)
    if not u or u["role"] not in ("ADMIN", "SUPER_ADMIN") or not u["mfa"]:
        raise HTTPException(403, "Forbidden")
    return u


async def target(id):
    u = await one("select * from users where id=:i", i=id)
    if not u:
        raise HTTPException(404, "Unknown user")
    return u


@router.get("/admin/users")
async def users(a=Depends(admin)):
    result = []
    for u in await query(
        "select * from users where role='USER' or (:super and role='ADMIN') order by created_at desc",
        super=a["role"] == "SUPER_ADMIN",
    ):
        details = await billing.summary(u["id"])
        usage = details["usage"]
        result.append(
            dict(
                **auth.public(u),
                suspended=u["suspended"],
                botCount=usage["bots"],
                conversationCount=usage["conversations"],
                updatedAt=u["created_at"],
                planId=details["effectivePlan"]["id"],
                subscription=details["subscription"],
            )
        )
    return dict(users=result)


@router.get("/admin/users/{id}")
async def profile(id: UUID, a=Depends(admin)):
    u = await target(id)
    account = await billing.summary(id)
    usage = account["usage"]
    owned = await bots.listing(u)
    summaries = [
        dict(
            id=b["id"],
            name=b.get("name"),
            botName=b["botName"],
            description=b.get("description"),
            themeColor=b.get("themeColor"),
            mode=b.get("mode"),
            createdAt=b["createdAt"],
            updatedAt=b["updatedAt"],
            visitorCount=b["_count"]["visitors"],
            conversationCount=b["_count"]["conversations"],
            knowledgeSourceCount=b["_count"]["knowledgeSources"],
        )
        for b in owned
    ]
    return dict(
        user={
            **auth.public(u),
            "updatedAt": u["created_at"],
            "suspended": u["suspended"],
        },
        canChangeRole=a["role"] == "SUPER_ADMIN"
        and u["role"] != "SUPER_ADMIN"
        and a["id"] != id,
        audit=await query(
            "select event,actor,created_at from audit where target=:i or target in (select id::text from bots where user_id=:u) order by id desc limit 50",
            i=str(id),
            u=id,
        ),
        bots=summaries,
        usage=dict(
            **usage, botCount=usage["bots"], conversationCount=usage["conversations"]
        ),
        planId=account["effectivePlan"]["id"],
        subscription=account["subscription"],
        payments=(await billing.history(u))["payments"],
        grants=await query(
            "select * from grants where owner=:i order by expires desc", i=id
        ),
    )


class Grant(BaseModel):
    planId: str
    reason: str = Field(
        default="Manual administrative grant", min_length=1, max_length=300
    )
    expiresAt: datetime | None = None


@router.patch("/admin/users/{id}/plan")
async def grant(id: UUID, p: Grant, a=Depends(admin)):
    u = await target(id)
    if u["role"] != "USER":
        raise HTTPException(403, "Protected account")
    now = datetime.now(timezone.utc)
    expiry = p.expiresAt or now + timedelta(days=30)
    if (
        not p.reason.strip()
        or p.planId not in plans.plans
        or not expiry.tzinfo
        or expiry <= now
    ):
        raise HTTPException(400, "Invalid grant")
    async with engine.begin() as c:
        if not await one(
            "select id from users where id=:i and role='USER' for update", c, i=id
        ):
            raise HTTPException(403, "Protected account")
        await query(
            "update grants set revoked=now() where owner=:i and revoked is null",
            c,
            i=id,
        )
        if p.planId != "FREE":
            await query(
                "insert into grants(owner,plan,actor,reason,expires) values(:i,:p,:a,:r,:e)",
                c,
                i=id,
                p=p.planId,
                a=a["id"],
                r=p.reason,
                e=expiry,
            )
        await auth.audit("grant-" + p.planId, a["id"], id, c)
        await plans.reconcile(id, c)
    data = await billing.summary(id)
    return dict(
        userId=id, planId=data["effectivePlan"]["id"], subscription=data["subscription"]
    )


@router.patch("/admin/users/{id}/access")
async def access(id: UUID, body: dict, a=Depends(admin)):
    if id == a["id"]:
        raise HTTPException(403, "Protected account")
    async with engine.begin() as c:
        u = await one("select * from users where id=:i for update", c, i=id)
        if not u:
            raise HTTPException(404, "Unknown account")
        role = body.get("role", u["role"])
        if (
            role not in ("ADMIN", "USER")
            or u["role"] == "SUPER_ADMIN"
            or ((role != u["role"] or role == "ADMIN") and a["role"] != "SUPER_ADMIN")
        ):
            raise HTTPException(403, "Forbidden")
        await query(
            "update users set role=:r,suspended=:s where id=:i",
            c,
            r=role,
            s=body.get("suspended", u["suspended"]),
            i=id,
        )
        await query("delete from sessions where user_id=:i", c, i=id)
        await auth.audit("access-change", a["id"], id, c)
    return {"success": True}


@router.delete("/admin/users/{id}")
async def delete(id: UUID, a=Depends(admin)):
    async with engine.begin() as c:
        u = await one("select * from users where id=:i for update", c, i=id)
        if not u:
            raise HTTPException(404, "Unknown account")
        if u["role"] != "USER":
            raise HTTPException(403, "Protected account")
        if await one("select id from subscriptions where owner=:i", c, i=id):
            raise HTTPException(409, "Reconcile payment records first")
        await query("update objects set deleting=true where owner=:i", c, i=id)
        await query("delete from codes where email=:e", c, e=u["email"])
        await query("delete from users where id=:i", c, i=id)
        await auth.audit("delete-user", a["id"], id, c)
    return dict(success=True, deletedUserId=id, deletedEmail=u["email"])


@router.get("/admin/bots/{id}")
async def bot(id: UUID, a=Depends(admin)):
    b = await bots.get(id, a)
    return dict(**b, user=auth.public(await target(b["userId"])))


@router.put("/admin/bots/{id}")
async def edit(id: UUID, body: dict, a=Depends(admin)):
    b = await bots.update(id, body, a)
    await auth.audit("edit-bot", a["id"], id)
    return b


@router.get("/admin/bots/{id}/conversations")
async def conversations(id: UUID, a=Depends(admin)):
    return await chat.visitors(str(id), a)


@router.get("/admin/bots/{id}/conversations/{vid}")
async def messages(id: UUID, vid: str, a=Depends(admin)):
    return await chat.visitor(str(id), vid, a)


class Contact(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    subject: str = Field(min_length=1, max_length=200, pattern=r"^[^\r\n]+$")
    message: str = Field(min_length=1, max_length=5000)


@router.post("/contact")
async def contact(body: Contact, request: Request):
    await auth.limit(
        "contact:" + (request.client.host if request.client else "local"), 5
    )
    await auth.mail(
        "ashwanikumarkharwar83+pagewise@gmail.com",
        body.subject,
        f"{body.name} <{body.email}>\n{body.subject}\n{body.message}",
    )
    return dict(success=True, message="Message sent successfully.")


@router.get("/sentry-example-api")
async def diagnostic(a=Depends(admin)):
    raise HTTPException(410, "Example diagnostic disabled")
