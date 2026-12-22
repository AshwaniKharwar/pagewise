import asyncio
import hmac
import json
import secrets
import time

import pytest
from fastapi import HTTPException

from app.db import one, query
from app.modules import billing, chat


@pytest.mark.parametrize("first", [True, False])
async def test_charged(client, owner, monkeypatch, first):
    for k, v in dict(
        KEY_ID="rzp_test_local",
        KEY_SECRET="secret",
        WEBHOOK_SECRET="hook",
        PLAN_PRO="plan_pro",
        PLAN_STARTER="plan_starter",
    ).items():
        monkeypatch.setenv("RAZORPAY_" + k, v)
    sid = "sub_" + secrets.token_hex(6)
    pid = "pay_" + secrets.token_hex(6)
    now = int(time.time())
    sub = dict(id=sid, plan_id="plan_pro", current_start=now, current_end=now + 2592000)
    payment = dict(id=pid, amount=199900, currency="INR", status="captured")

    async def fake(path, *args):
        return payment if path.startswith("payments/") else sub

    monkeypatch.setattr(billing, "provider", fake)
    assert (await client.post("/api/create-order", json={"planId": "PRO"})).is_success
    assert (
        await client.post("/api/create-order", json={"planId": "STARTER"})
    ).status_code == 409
    raw = json.dumps(
        dict(
            event="subscription.charged",
            payload=dict(subscription=dict(entity=sub), payment=dict(entity=payment)),
        )
    ).encode()

    async def hook():
        return await client.post(
            "/api/webhooks/razorpay",
            content=raw,
            headers={"X-Razorpay-Signature": hmac.digest(b"hook", raw, "sha256").hex()},
        )

    async def check():
        return await client.post(
            "/api/verify-payment",
            json=dict(
                razorpay_subscription_id=sid,
                razorpay_payment_id=pid,
                razorpay_signature=hmac.digest(
                    b"secret", f"{pid}|{sid}".encode(), "sha256"
                ).hex(),
            ),
        )

    assert (await client.post("/api/webhooks/razorpay", content=raw)).status_code == 400
    for fn in [hook, check, hook] if first else [check, hook, check]:
        assert (await fn()).is_success
    assert len((await client.get("/api/billing/history")).json()["payments"]) == 1
    assert (await client.get("/api/billing")).json()["effectivePlan"]["id"] == "PRO"
    assert (await client.post("/api/billing/cancel")).is_success


async def test_last_credit(bot):
    b = await one("select * from bots where id=:i", i=bot["id"])
    await query(
        "insert into credits(owner,request_id,bot_id,result) select :u,n::text,:b,'{}' from generate_series(1,99) n",
        u=b["user_id"],
        b=b["id"],
    )
    outcomes = await asyncio.gather(
        chat.reserve(b, "a", "a"), chat.reserve(b, "b", "b"), return_exceptions=True
    )
    assert outcomes.count(None) == 1
    assert any(isinstance(x, HTTPException) and x.status_code == 429 for x in outcomes)


async def test_upgrade(client, bot, owner, monkeypatch):
    sid = secrets.token_hex()
    uid = owner["id"]
    await query(
        "insert into subscriptions(owner,plan,provider_id,status,starts,ends) values(:u,'STARTER',:s,'ACTIVE',now(),now()+interval '1 month')",
        u=uid,
        s=sid,
    )
    monkeypatch.setenv("RAZORPAY_PLAN_PRO", "plan_pro")
    monkeypatch.setenv("RAZORPAY_ALLOW_ADJUSTMENT", "1")
    monkeypatch.setenv("RAZORPAY_KEY_ID", "rzp_test_test")
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", "example")
    import httpx

    async def fake(self, method, url, **kw):
        assert method == "PATCH"
        return httpx.Response(200, json={"plan_id": "plan_pro"})

    monkeypatch.setattr(httpx.AsyncClient, "request", fake)
    assert "Upgrade" in (await billing.change({"planId": "PRO"}, owner))["message"]
    from app.db import engine

    n = int(time.time())
    async with engine.begin() as c:
        await billing.apply(
            c,
            dict(plan_id="plan_pro", id=sid, current_start=n, current_end=n + 3200000),
            dict(
                amount=50000, currency="INR", status="captured", id=secrets.token_hex()
            ),
        )
    assert (await billing.summary(uid))["effectivePlan"]["id"] == "PRO"
    assert (await billing.preferred(bot["id"], owner))["success"]
    await query(
        "update subscriptions set status='FAILED',ends=now()-interval '2 days' where owner=:i",
        i=uid,
    )
    assert (await billing.summary(uid))["effectivePlan"]["id"] == "PRO"
    await query(
        "update subscriptions set ends=now()-interval '4 days' where owner=:i", i=uid
    )
    assert (await billing.summary(uid))["effectivePlan"]["id"] == "FREE"

    async def sink(*args):
        pass

    monkeypatch.setattr(billing.auth, "mail", sink)
    await billing.maintain()


async def test_fallback(client, owner, monkeypatch):
    await query(
        "insert into subscriptions(owner,plan,provider_id,status,starts,ends) values(:u,'PRO',:s,'ACTIVE',now(),now()+interval '1 month')",
        u=owner["id"],
        s=secrets.token_hex(),
    )

    async def fake(*a):
        return {}

    monkeypatch.setattr(billing, "provider", fake)
    assert (
        "renewal"
        in (
            await client.post("/api/billing/change", json={"planId": "STARTER"})
        ).json()["message"]
    )
    assert (await client.get("/api/billing")).json()["subscription"][
        "cancelAtPeriodEnd"
    ]


async def test_webhook_states(client, owner, monkeypatch):
    sid = secrets.token_hex()
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", "example")
    await query(
        "insert into subscriptions(owner,plan,provider_id,status,starts,ends) values(:u,'PRO',:s,'ACTIVE',now()-interval '1 month',now()-interval '1 hour')",
        u=owner["id"],
        s=sid,
    )
    for kind in ("pending", "cancelled"):
        raw = json.dumps(
            dict(
                event="subscription." + kind,
                payload=dict(
                    subscription=dict(entity=dict(id=sid, current_end=int(time.time())))
                ),
            )
        ).encode()
        assert (
            await client.post(
                "/api/webhooks/razorpay",
                content=raw,
                headers={
                    "X-Razorpay-Signature": hmac.digest(b"example", raw, "sha256").hex()
                },
            )
        ).is_success
    assert (await billing.latest(owner["id"]))["status"] == "CANCELLED"
    assert (
        await client.post("/api/billing/change", json={"planId": "FREE"})
    ).status_code == 400
    assert (
        await client.post("/api/create-order", json={"planId": "FREE"})
    ).status_code == 400
    assert (await client.post("/api/verify-payment", json={})).status_code == 400
    assert (
        await client.post("/api/create-order", json={"planId": "PRO"})
    ).status_code == 503


async def test_review_and_retry(client, owner, monkeypatch):
    uid = owner["id"]
    monkeypatch.setenv("RAZORPAY_KEY_ID", "rzp_test_mock")
    monkeypatch.setenv("RAZORPAY_PLAN_STARTER", "plan_s")
    monkeypatch.delenv("RAZORPAY_KEY_SECRET", raising=False)
    path = "/api/create-order"
    assert (await client.post(path, json=dict(planId="STARTER"))).status_code == 503
    assert (await billing.latest(uid))["status"] == "REVIEW"
    sid = secrets.token_hex()
    await query(
        "update subscriptions set status='PENDING',provider_id=:s where owner=:u",
        s=sid,
        u=uid,
    )
    assert (await client.post(path, json={"planId": "STARTER"})).json()[
        "subscription_id"
    ] == sid
    assert (await client.post("/api/billing/cancel")).status_code == 400
    assert (
        await client.post("/api/billing/change", json=dict(planId="PRO"))
    ).status_code == 409
    from app.db import engine

    async with engine.begin() as c:
        with pytest.raises(HTTPException):
            await billing.apply(c, {"id": sid}, {"amount": 1})
        with pytest.raises(HTTPException):
            await billing.apply(c, {"id": "missing"}, {})
    await query(
        "update subscriptions set status='ACTIVE',ends=now()+interval '2 days',starts=now() where owner=:i",
        i=uid,
    )
    monkeypatch.setenv("RAZORPAY_PLAN_PRO", "plan_pro")
    monkeypatch.setenv("RAZORPAY_ALLOW_ADJUSTMENT", "1")

    async def failed(path, data=None, method=None):
        if method == "PATCH":
            raise HTTPException(502, "Unsupported")
        return {"plan_id": "plan_s"}

    monkeypatch.setattr(billing, "provider", failed)
    assert (
        await client.post("/api/billing/change", json=dict(planId="PRO"))
    ).is_success
    assert (await client.post("/api/billing/cancel")).is_success


async def test_provider_failure(owner, monkeypatch):
    import httpx

    monkeypatch.setenv("RAZORPAY_KEY_ID", "rzp_test_placeholder")
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", "example")

    async def denied(self, *a, **kw):
        return httpx.Response(403)

    monkeypatch.setattr(httpx.AsyncClient, "request", denied)
    with pytest.raises(HTTPException):
        await billing.provider("subscriptions")
    monkeypatch.setenv("RAZORPAY_PLAN_PRO", "p")
    monkeypatch.setenv("RAZORPAY_ALLOW_ADJUSTMENT", "1")
    await query(
        "insert into subscriptions(owner,provider_id,plan,status) values(:i,:s,'STARTER','ACTIVE')",
        i=owner["id"],
        s=secrets.token_hex(),
    )

    async def uncertain(*args):
        if len(args) > 1:
            raise HTTPException(502)
        return {"plan_id": "unrecognized"}

    monkeypatch.setenv("RAZORPAY_PLAN_STARTER", "s")
    monkeypatch.setattr(billing, "provider", uncertain)
    with pytest.raises(HTTPException):
        await billing.change(dict(planId="PRO"), owner)
    assert (await billing.latest(owner["id"]))["status"] == "ACTIVE"
