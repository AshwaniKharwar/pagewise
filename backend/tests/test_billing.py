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
