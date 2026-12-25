import hashlib
import hmac
import json
import os
import re
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request

from app.db import engine, one, query, required
from app.modules import auth, plans

router = APIRouter(prefix="/api")


def verify(raw, signature, name):
    secret = os.getenv(name)
    if (
        not secret
        or not isinstance(signature, str)
        or not hmac.compare_digest(
            hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest(), signature
        )
    ):
        raise HTTPException(400, "Invalid signature")


async def provider(path, data=None, method="POST"):
    kid = os.getenv("RAZORPAY_KEY_ID", "")
    if not kid.startswith("rzp_test_") or not os.getenv("RAZORPAY_KEY_SECRET"):
        raise HTTPException(503, "Razorpay test credentials required")
    async with httpx.AsyncClient(
        auth=(kid, os.environ["RAZORPAY_KEY_SECRET"]), timeout=12
    ) as client:
        try:
            r = await client.request(
                method if data is not None else "GET",
                "https://api.razorpay.com/v1/" + path,
                json=data,
            )
        except httpx.RequestError:
            raise HTTPException(502, "Unable to reach Razorpay") from None
        if r.is_error:
            raise HTTPException(502, "Provider request failed")
        return r.json()


async def latest(uid, c=None, *, lock=False):
    return await one(
        "select * from subscriptions where owner=:i and status not in ('ENDED','RETIRED')"
        " order by created desc limit 1" + (" for update" if lock else ""),
        c,
        i=uid,
    )


def can_replace_starter(s):
    return bool(
        s
        and s["plan"] == "STARTER"
        and s["provider_id"]
        and s["ends"]
        and (
            s["status"] == "CANCELLED"
            or (s["status"] == "ACTIVE" and not s["scheduled"])
        )
    )


def serialize(s):
    if not s or not s["ends"]:
        return None
    remaining = s["ends"] > datetime.now(timezone.utc)
    status = "CANCELLED" if s["status"] == "RETIRED" else s["status"]
    return dict(
        id=s["id"],
        planId=s["plan"],
        planName=s["plan"].title(),
        status=status if remaining else "EXPIRED",
        currentPeriodStart=s["starts"],
        currentPeriodEnd=s["ends"],
        cancelAtPeriodEnd=remaining and status == "CANCELLED",
        accessUntil=s["ends"] if remaining else None,
        amountRupees=plans.plans[s["plan"]][2],
    )


async def summary(uid) -> dict:
    plan, start, reset = await plans.entitlement(uid)
    mandate = await latest(uid)
    replace_starter = can_replace_starter(mandate)
    pending_plan = (
        mandate["plan"]
        if mandate and mandate["status"] == "PENDING" and mandate["provider_id"]
        else None
    )
    checkout_plans = []
    if not mandate:
        checkout_plans = ["STARTER", "PRO"]
    elif replace_starter:
        checkout_plans = ["PRO"]
    elif pending_plan:
        checkout_plans = [pending_plan]

    s = mandate
    if not s or not s["ends"]:
        s = await one(
            "select * from subscriptions where owner=:i and status='RETIRED' and ends>now() order by ends desc limit 1",
            i=uid,
        )
    usage = await required(
        """select (select count(*) from bots where user_id=:i) as bots,
    (select count(*) from credits where owner=:i and result is not null and created_at>=:t) as conversations,
    cast(:reset as timestamptz) as "nextReset" """,
        i=uid,
        t=start,
        reset=reset,
    )
    return dict(
        plans=[plans.catalog(k) for k in plans.plans],
        effectivePlan=plans.catalog(plan),
        subscription=serialize(s),
        checkout=dict(
            planIds=checkout_plans,
            replaceStarter=replace_starter,
            pendingPlanId=pending_plan,
        ),
        usage=dict(
            **usage,
            windowDays=30,
            maxBots=plans.plans[plan][0],
            maxConversations=plans.plans[plan][1],
        ),
    )


@router.get("/billing")
async def info(u=Depends(auth.user)):
    return await summary(u["id"])


@router.get("/billing/history")
async def history(u=Depends(auth.user)):
    rows = await query(
        "select p.*,s.provider_id,s.plan from payments p join subscriptions s on s.id=p.subscription_id where s.owner=:i order by p.created desc",
        i=u["id"],
    )
    return dict(
        payments=[
            dict(
                id=r["id"],
                planId=r["plan"],
                planName=r["plan"].title(),
                amount=r["amount"],
                amountRupees=r["amount"] / 100,
                currency="INR",
                status="PAID",
                razorpayOrderId=r["provider_id"],
                razorpaySubscriptionId=r["provider_id"],
                razorpayPaymentId=r["id"],
                createdAt=r["created"],
            )
            for r in rows
        ]
    )


async def notify(c, uid, key, text):
    await query(
        "insert into mail_queue select :k,email,'Pagewise subscription',:t from users where id=:i on conflict do nothing",
        c,
        k=key,
        t=text,
        i=uid,
    )


@router.post("/billing/cancel")
async def cancel(u=Depends(auth.user)):
    return await cancel_subscription(u["id"])


async def cancel_subscription(uid, expected_id=None):
    async with engine.begin() as c:
        s = await latest(uid, c, lock=True)
        if (
            not s
            or (expected_id is not None and s["id"] != expected_id)
            or s["status"] not in ("ACTIVE", "CANCELLED")
        ):
            raise HTTPException(400, "No active subscription")
        if s["status"] == "ACTIVE":
            await provider(
                "subscriptions/" + s["provider_id"] + "/cancel",
                {"cancel_at_cycle_end": 1},
            )
            s = await required(
                "update subscriptions set status='CANCELLED' where id=:i returning *",
                c,
                i=s["id"],
            )
            await notify(
                c,
                uid,
                "cancel:" + str(s["id"]),
                "Access continues until the current period ends.",
            )
    return dict(
        success=True, subscription=serialize(s), message="Cancelled at period end"
    )


@router.post("/billing/preferred/{bot}")
async def preferred(bot: str, u=Depends(auth.user)):
    from app.modules.bots import owned

    await owned(bot, u)
    await query("update bots set preferred=(id=:b) where user_id=:i", b=bot, i=u["id"])
    await plans.reconcile(u["id"])
    return {"success": True}


async def retire_starter(c, s, pro_plan):
    if not os.getenv("RAZORPAY_KEY_SECRET"):
        raise HTTPException(503, "Razorpay test credentials required")
    target = await provider("plans/" + pro_plan)
    item = target.get("item") or {}
    if (
        target.get("id") != pro_plan
        or target.get("period") != "monthly"
        or target.get("interval") != 1
        or item.get("amount") != plans.plans["PRO"][2] * 100
        or item.get("currency") != "INR"
    ):
        raise HTTPException(
            503, "The configured Razorpay Pro plan does not match billing"
        )

    provider_id = s["provider_id"]
    path = "subscriptions/" + provider_id
    closed = ("cancelled", "completed", "expired")
    current = await provider(path)
    if (
        current.get("id") != provider_id
        or not os.getenv("RAZORPAY_PLAN_STARTER")
        or current.get("plan_id") != os.getenv("RAZORPAY_PLAN_STARTER")
        or current.get("has_scheduled_changes")
    ):
        raise HTTPException(409, "The Starter mandate needs review before upgrading")
    if current.get("status") not in closed:
        try:
            current = await provider(path + "/cancel", {"cancel_at_cycle_end": False})
        except HTTPException:
            current = await provider(path)
    if current.get("id") != provider_id or current.get("status") not in closed:
        raise HTTPException(
            409, "Razorpay has not closed the Starter mandate. Try upgrading again."
        )

    # The old mandate is closed. Its already paid period remains available during checkout.
    await query(
        "update subscriptions set status='RETIRED',scheduled=null where id=:i",
        c,
        i=s["id"],
    )


@router.post("/create-order")
async def order(body: dict, u=Depends(auth.user)):
    k = body.get("planId")
    if k not in ("STARTER", "PRO"):
        raise HTTPException(400, "Invalid plan")
    pid = os.getenv("RAZORPAY_PLAN_" + k)
    if not pid or not os.getenv("RAZORPAY_KEY_ID", "").startswith("rzp_test_"):
        raise HTTPException(503, "Configure test plans")
    uid = u["id"]
    async with engine.begin() as c:
        await one("select id from users where id=:i for update", c, i=uid)
        s = await latest(uid, c, lock=True)
        if s and s["status"] == "PENDING" and s["provider_id"] and s["plan"] == k:
            return dict(
                subscription_id=s["provider_id"],
                amount=plans.plans[k][2] * 100,
                currency="INR",
                planId=k,
                planName=k.title(),
                keyId=os.getenv("RAZORPAY_KEY_ID"),
            )
        if (
            s
            and k == "PRO"
            and body.get("replaceStarter") is True
            and can_replace_starter(s)
        ):
            await retire_starter(c, s, pid)
        elif s:
            raise HTTPException(
                409, "An existing mandate must be updated from billing."
            )
        s = await required(
            "insert into subscriptions(owner,plan) values(:i,:k) returning *",
            c,
            i=uid,
            k=k,
        )
    try:
        created = await provider(
            "subscriptions",
            dict(
                plan_id=pid,
                total_count=120,
                quantity=1,
                notes={"reference": str(s["id"])},
            ),
        )
        provider_id = created.get("id")
        if not isinstance(provider_id, str) or not provider_id:
            raise HTTPException(502, "Razorpay did not return a subscription ID")
    except Exception:
        await query("update subscriptions set status='REVIEW' where id=:i", i=s["id"])
        raise
    await query(
        "update subscriptions set provider_id=:p where id=:i",
        p=provider_id,
        i=s["id"],
    )
    return dict(
        subscription_id=provider_id,
        amount=plans.plans[k][2] * 100,
        currency="INR",
        planId=k,
        planName=k.title(),
        keyId=os.getenv("RAZORPAY_KEY_ID"),
    )


@router.post("/billing/change")
async def change(body: dict, u=Depends(auth.user)):
    k = body.get("planId")
    if k not in ("PRO", "STARTER"):
        raise HTTPException(400, "Unknown plan")
    async with engine.begin() as c:
        s = await one(
            "update subscriptions set scheduled=:p where owner=:i and status='ACTIVE' and plan<>:p and scheduled is null returning *",
            c,
            i=u["id"],
            p=k,
        )
        if not s:
            raise HTTPException(409, "Unable to schedule this change")
    path = "subscriptions/" + s["provider_id"]
    if (
        k == "PRO"
        and os.getenv("RAZORPAY_ALLOW_ADJUSTMENT") == "1"
        and os.getenv("RAZORPAY_PLAN_PRO")
    ):
        try:
            updated = await provider(
                path,
                dict(plan_id=os.environ["RAZORPAY_PLAN_PRO"], schedule_change_at="now"),
                "PATCH",
            )
            if updated.get("plan_id") == os.environ["RAZORPAY_PLAN_PRO"]:
                return {
                    "message": "Upgrade requested. Access changes after a verified charge."
                }
        except HTTPException:
            current = await provider(path)
            if current.get("plan_id") != os.getenv("RAZORPAY_PLAN_STARTER"):
                raise HTTPException(409, "Review provider status") from None
    await cancel_subscription(u["id"], expected_id=s["id"])
    return {
        "message": "Current access continues until renewal. Authorize the new plan then."
    }


async def apply(c, sub, payment):
    s = await one(
        "select * from subscriptions where provider_id=:i for update", c, i=sub["id"]
    )
    if not s:
        raise HTTPException(404, "Unknown subscription")
    recorded = await one(
        "select subscription_id,amount from payments where id=:p",
        c,
        p=payment.get("id"),
    )
    if recorded and (
        recorded["subscription_id"] != s["id"]
        or recorded["amount"] != payment.get("amount")
    ):
        raise HTTPException(409, "Payment already recorded for a different charge")
    adjustment = (
        s["scheduled"] == "PRO"
        and sub.get("plan_id") == os.getenv("RAZORPAY_PLAN_PRO")
        and bool(os.getenv("RAZORPAY_PLAN_PRO"))
    )
    if payment.get("subscription_id", sub["id"]) != sub["id"]:
        raise HTTPException(400, "Payment subscription mismatch")
    if adjustment:
        s["plan"] = "PRO"
        if not 0 < payment.get("amount", 0) <= 199900:
            raise HTTPException(400, "Invalid adjustment")
    amount = (
        payment["amount"] if adjustment or recorded else plans.plans[s["plan"]][2] * 100
    )
    if (
        not payment.get("id")
        or not sub.get("current_start")
        or not os.getenv("RAZORPAY_PLAN_" + s["plan"])
        or payment.get("amount") != amount
        or payment.get("currency") != "INR"
        or payment.get("status") != "captured"
        or sub.get("plan_id") != os.getenv("RAZORPAY_PLAN_" + s["plan"])
        or not sub.get("current_end")
        or sub["current_end"] <= sub["current_start"]
    ):
        raise HTTPException(400, "Unconfirmed payment")
    added = await one(
        "insert into payments(id,subscription_id,amount) values(:p,:s,:a) on conflict do nothing returning id",
        c,
        p=payment["id"],
        s=s["id"],
        a=amount,
    )
    if not added:
        recorded = await one(
            "select subscription_id,amount from payments where id=:p",
            c,
            p=payment["id"],
        )
        if (
            not recorded
            or recorded["subscription_id"] != s["id"]
            or recorded["amount"] != amount
        ):
            raise HTTPException(409, "Payment already recorded for a different charge")
    if added and s["status"] != "ENDED":
        updated = await one(
            """update subscriptions set plan=:plan,scheduled=case when :adjust then null else scheduled end,status=case when status in ('CANCELLED','RETIRED') then status else 'ACTIVE' end,
        starts=to_timestamp(:a),ends=to_timestamp(:b) where id=:i and (ends is null or ends<to_timestamp(:b) or (:adjust and ends=to_timestamp(:b))) returning *""",
            c,
            plan=s["plan"],
            adjust=adjustment,
            a=sub["current_start"],
            b=sub["current_end"],
            i=s["id"],
        )
        if updated:
            s = updated
            await notify(c, s["owner"], payment["id"], s["plan"] + " payment received")
            await plans.reconcile(s["owner"], c)
    return dict(
        success=True,
        subscriptionId=sub["id"],
        paymentId=payment["id"],
        planId=s["plan"],
        planName=s["plan"].title(),
        currentPeriodEnd=s["ends"],
        message="Payment verified",
    )


@router.post("/verify-payment")
async def checkout(body: dict, u=Depends(auth.user)):
    sid = body.get("razorpay_subscription_id", "")
    pid = body.get("razorpay_payment_id", "")
    if not re.fullmatch("pay_[a-zA-Z0-9]+", pid) or not await one(
        "select id from subscriptions where provider_id=:s and owner=:i",
        s=sid,
        i=u["id"],
    ):
        raise HTTPException(400, "Invalid checkout")
    verify(
        f"{pid}|{sid}".encode(), body.get("razorpay_signature"), "RAZORPAY_KEY_SECRET"
    )
    sub = await provider("subscriptions/" + sid)
    payment = await provider("payments/" + pid)
    if (
        sub.get("id") != sid
        or payment.get("id") != pid
        or payment.get("subscription_id", sid) != sid
    ):
        raise HTTPException(400, "Checkout reference mismatch")
    async with engine.begin() as c:
        return await apply(c, sub, payment)


@router.post("/webhooks/razorpay")
async def hook(request: Request):
    raw = await request.body()
    verify(raw, request.headers.get("x-razorpay-signature"), "RAZORPAY_WEBHOOK_SECRET")
    try:
        data = json.loads(raw)
        event = data["event"]
        if not isinstance(event, str) or not isinstance(data.get("payload"), dict):
            raise ValueError
        if event == "subscription.charged":
            for kind in ("subscription", "payment"):
                if not data["payload"][kind]["entity"]["id"]:
                    raise ValueError
    except (ValueError, TypeError, KeyError):
        raise HTTPException(400, "Invalid event") from None
    ref = request.headers.get("x-razorpay-event-id") or hashlib.sha256(raw).hexdigest()
    async with engine.begin() as c:
        if not await one(
            "insert into provider_events(id,kind) values(:r,:e) on conflict do nothing returning id",
            c,
            r=ref,
            e=event,
        ):
            return {"ok": True}
        sub = data["payload"].get("subscription", {}).get("entity")
        if event == "subscription.charged":
            await apply(c, sub, data["payload"]["payment"]["entity"])
        elif sub and event in (
            "subscription.cancelled",
            "subscription.completed",
            "subscription.halted",
            "subscription.pending",
        ):
            await query(
                """update subscriptions set status=:s where provider_id=:i and status not in ('ENDED','CANCELLED','RETIRED') and (ends is null or ends<=to_timestamp(:t))""",
                c,
                s="FAILED" if event.endswith(("halted", "pending")) else "CANCELLED",
                i=sub["id"],
                t=sub.get("current_end") or data.get("created_at", 0),
            )
    return {"ok": True}


async def maintain():
    rows = await query(
        """update subscriptions set status='ENDED' where status in ('CANCELLED','RETIRED') and ends<=now() returning owner"""
    )
    rows += await query(
        "select distinct owner from grants where expires<=now() union select owner from subscriptions where status='FAILED' and ends+interval '3 days'<=now()"
    )
    for r in rows:
        await plans.reconcile(r["owner"])
    async with engine.begin() as c:
        mail = await one("select * from mail_queue limit 1 for update skip locked", c)
        if mail:
            await auth.mail(mail["recipient"], mail["subject"], mail["body"])
            await query("delete from mail_queue where id=:k", c, k=mail["id"])
