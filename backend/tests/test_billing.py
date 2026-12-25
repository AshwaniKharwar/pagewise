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


@pytest.mark.parametrize("status", ["ACTIVE", "CANCELLED"])
async def test_checkout_replaces_starter_without_losing_paid_access(
    client, owner, monkeypatch, status
):
    from app.db import engine

    uid = owner["id"]
    sid = "sub_" + secrets.token_hex()
    pro_id = "sub_" + secrets.token_hex()
    starter = await one(
        """insert into subscriptions(owner,plan,provider_id,status,scheduled,starts,ends)
        values(:u,'STARTER',:s,:status,:scheduled,now()-interval '1 day',now()+interval '29 days')
        returning id,ends""",
        u=uid,
        s=sid,
        status=status,
        scheduled="PRO" if status == "CANCELLED" else None,
    )
    for name, value in {
        "KEY_ID": "rzp_test_mock",
        "KEY_SECRET": "secret",
        "PLAN_STARTER": "plan_starter",
        "PLAN_PRO": "plan_pro",
    }.items():
        monkeypatch.setenv("RAZORPAY_" + name, value)

    provider_status = "active"
    cancellation_allowed = False
    pro_creations = 0

    async def fake(path, data=None):
        nonlocal provider_status, pro_creations
        if path == "plans/plan_pro":
            return dict(
                id="plan_pro",
                period="monthly",
                interval=1,
                item=dict(amount=199900, currency="INR"),
            )
        if path == f"subscriptions/{sid}":
            return dict(id=sid, plan_id="plan_starter", status=provider_status)
        if path == f"subscriptions/{sid}/cancel":
            assert data == {"cancel_at_cycle_end": False}
            if cancellation_allowed:
                provider_status = "cancelled"
                if status == "ACTIVE":
                    return dict(id=sid, status=provider_status)
            # A failed response can leave the provider operation applied.
            raise HTTPException(502)
        assert path == "subscriptions"
        assert provider_status == "cancelled"
        assert data["plan_id"] == "plan_pro"
        pro_creations += 1
        return dict(id=pro_id)

    monkeypatch.setattr(billing, "provider", fake)
    path = "/api/create-order"
    assert (await client.get("/api/billing")).json()["checkout"]["replaceStarter"]
    assert (await client.post(path, json={"planId": "PRO"})).status_code == 409
    upgrade = {"planId": "PRO", "replaceStarter": True}
    assert (await client.post(path, json=upgrade)).status_code == 409
    assert (await billing.latest(uid))["status"] == status
    assert pro_creations == 0

    cancellation_allowed = True
    for _ in range(2):
        response = await client.post(path, json=upgrade)
        assert response.status_code == 200
        assert response.json()["subscription_id"] == pro_id
    assert pro_creations == 1
    before_payment = (await client.get("/api/billing")).json()
    assert before_payment["effectivePlan"]["id"] == "STARTER"
    assert before_payment["subscription"]["status"] == "CANCELLED"
    assert before_payment["checkout"]["pendingPlanId"] == "PRO"
    assert (await client.post(path, json={"planId": "STARTER"})).status_code == 409
    assert await one(
        "select status,ends from subscriptions where id=:i", i=starter["id"]
    ) == {"status": "RETIRED", "ends": starter["ends"]}

    now = int(time.time())
    async with engine.begin() as c:
        await billing.apply(
            c,
            dict(
                id=pro_id,
                plan_id="plan_pro",
                current_start=now,
                current_end=now + 2592000,
            ),
            dict(
                id="pay_" + secrets.token_hex(),
                currency="INR",
                amount=199900,
                status="captured",
            ),
        )
    after_payment = (await client.get("/api/billing")).json()
    assert after_payment["effectivePlan"]["id"] == "PRO"
    assert after_payment["subscription"]["status"] == "ACTIVE"
    assert after_payment["checkout"]["planIds"] == []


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


async def test_anniversary(owner):
    from datetime import datetime, timezone

    from app.modules import plans

    uid = owner["id"]
    await query(
        "update users set created_at='2024-01-31 10:00:00+00' where id=:u", u=uid
    )
    for year, last in [(2024, 29), (2025, 28)]:
        cycle = await plans.free_cycle(
            uid, at=datetime(year, 3, 15, tzinfo=timezone.utc)
        )
        assert cycle["start"] == datetime(year, 2, last, 10, tzinfo=timezone.utc)
        assert cycle["end"] == datetime(year, 3, 31, 10, tzinfo=timezone.utc)


async def test_voice_and_text_race(client, owner, bot, monkeypatch):
    async def transcribe(*args):
        return "Hello"

    monkeypatch.setattr(chat, "transcribe", transcribe)
    await query(
        "insert into credits(owner,request_id,bot_id,result) select :u,n::text,:b,'{}' from generate_series(1,99) n",
        u=owner["id"],
        b=bot["id"],
    )
    p = dict(botId=bot["id"], sessionId=secrets.token_hex())
    responses = await asyncio.gather(
        client.post("/api/chat", json=dict(**p, message="Hello")),
        client.post("/api/chat/voice", json=dict(**p, audioData="audio")),
    )
    assert sorted(r.status_code for r in responses) == [200, 429]
    assert (
        len(await query("select id from conversations where bot_id=:b", b=bot["id"]))
        == 1
    )


async def test_expiring_grant_and_reactivation(client, owner, bot):
    from app.modules import plans

    uid = owner["id"]
    await query(
        "insert into subscriptions(owner,plan,status,starts,ends) values(:u,'STARTER','ACTIVE',now(),now()+interval '1 month')",
        u=uid,
    )
    await query(
        "insert into grants(owner,plan,expires) values(:u,'PRO',now()+interval '1 day')",
        u=uid,
    )
    second = await client.post(
        "/api/bots", json=dict(name="New", botName=secrets.token_hex())
    )
    assert second.status_code == 201
    bid = second.json()["id"]
    await billing.preferred(bid, owner)
    await query("update grants set expires=now() where owner=:u", u=uid)
    await plans.reconcile(uid)
    assert (await billing.summary(uid))["effectivePlan"]["id"] == "STARTER"
    bots = (await client.get("/api/bots")).json()
    assert len(bots) == 2 and [b["id"] for b in bots if b["active"]] == [bid]
    await query("update subscriptions set plan='PRO' where owner=:u", u=uid)
    await plans.reconcile(uid)
    assert all(b["active"] for b in (await client.get("/api/bots")).json())


async def test_renewal_and_replayed_payment(owner, monkeypatch):
    from app.db import engine

    monkeypatch.setenv("RAZORPAY_PLAN_PRO", "pro")
    sid = secrets.token_hex()
    now = int(time.time())
    await query(
        "insert into subscriptions(owner,provider_id,plan,status,starts,ends) values(:i,:s,'PRO','FAILED',now()-interval '1 month',now()-interval '1 hour')",
        i=owner["id"],
        s=sid,
    )
    sub = dict(id=sid, current_start=now, current_end=now + 2592000, plan_id="pro")
    payment = dict(
        id=secrets.token_hex(), amount=199900, currency="INR", status="captured"
    )
    async with engine.begin() as c:
        with pytest.raises(HTTPException):
            await billing.apply(c, sub, dict(**payment, subscription_id="wrong"))
        await billing.apply(c, sub, payment)
        await billing.apply(c, sub, payment)
        with pytest.raises(HTTPException):
            await billing.apply(c, sub, {**payment, "amount": 1})
    assert (await billing.latest(owner["id"]))["status"] == "ACTIVE"
    assert len((await billing.history(owner))["payments"]) == 1
    assert (await billing.summary(owner["id"]))["usage"][
        "nextReset"
    ].timestamp() == sub["current_end"]
