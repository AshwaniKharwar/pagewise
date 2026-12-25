import json
from pathlib import Path

from app.db import one, query, required

_catalog = {
    p["id"]: p
    for p in json.loads((Path(__file__).parents[1] / "plans.json").read_text())
}
plans = {
    k: (v["maxBots"], v["maxConversations"], v["amountRupees"])
    for k, v in _catalog.items()
}


def catalog(k):
    return _catalog[k]


async def free_cycle(uid, c=None, at=None):
    # Anchor both boundaries to signup so a short month never moves the anniversary.
    return await required(
        """
    with account as (select created_at as signup,coalesce(cast(:at as timestamptz),now()) as today from users where id=:i)
    select signup+make_interval(months=>n) as start,signup+make_interval(months=>n+1) as "end"
    from account,lateral generate_series(0,extract(year from age(today,signup))::int*12+12) n
    where signup+make_interval(months=>n)<=today order by n desc limit 1""",
        c,
        i=uid,
        at=at,
    )


async def entitlement(uid, c=None):
    sub = await one(
        """select * from subscriptions where owner=:i and starts<=now() and
    ((status in ('ACTIVE','CANCELLED','RETIRED') and ends>now()) or (status='FAILED' and ends+interval '3 days'>now()))
    order by (status='RETIRED'),starts desc limit 1""",
        c,
        i=uid,
    )
    grant = await one(
        "select plan from grants where owner=:i and revoked is null and expires>now() order by plan='PRO' desc limit 1",
        c,
        i=uid,
    )
    plan = sub["plan"] if sub else "FREE"
    if grant and plans[grant["plan"]] > plans[plan]:
        plan = grant["plan"]
    if sub:
        return plan, sub["starts"], sub["ends"]
    row = await free_cycle(uid, c)
    return plan, row["start"], row["end"]


async def allowance(uid, c=None):
    plan, start, _ = await entitlement(uid, c)
    return plan, start


async def reconcile(uid, c=None):
    plan, _ = await allowance(uid, c)
    await query(
        """with ranked as (select id,row_number() over(order by preferred desc,created_at,id)<=:n as enabled from bots where user_id=:i)
    update bots b set active=r.enabled from ranked r where b.id=r.id and b.active<>r.enabled""",
        c,
        i=uid,
        n=plans[plan][0],
    )
