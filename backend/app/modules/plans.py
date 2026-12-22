from app.db import one, query, required

plans = {"FREE": (1, 100, 0), "STARTER": (1, 1000, 999), "PRO": (2, 2500, 1999)}


def catalog(k):
    bots, credits, price = plans[k]
    return dict(
        id=k,
        name=k.title(),
        amountRupees=price,
        amountPaise=price * 100,
        maxBots=bots,
        maxConversations=credits,
        interval="month",
        isPaid=bool(price),
        showBranding=not price,
        popular=k == "PRO",
        description=f"{k.title()} plan",
        features=[
            f"{bots} AI assistant(s)",
            f"{credits:,} AI credits monthly",
            "Chat mode",
            "No branding" if price else "BotWebAI branding",
        ],
    )


async def allowance(uid, c=None):
    row = await required(
        """select u.created_at + make_interval(months=>n) as start from users u, lateral generate_series(0,extract(year from age(now(),u.created_at))::int*12+12) n where u.id=:i and u.created_at+make_interval(months=>n)<=now() order by n desc limit 1""",
        c,
        i=uid,
    )
    sub = await one(
        """select * from subscriptions where owner=:i and starts<=now() and
    ((status in ('ACTIVE','CANCELLED') and ends>now()) or (status='FAILED' and ends+interval '3 days'>now())) order by starts desc limit 1""",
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
    return plan, sub["starts"] if sub else row["start"]


async def reconcile(uid, c=None):
    plan, _ = await allowance(uid, c)
    await query(
        """with ranked as (select id,row_number() over(order by preferred desc,created_at,id)<=:n as enabled from bots where user_id=:i)
    update bots b set active=r.enabled from ranked r where b.id=r.id and b.active<>r.enabled""",
        c,
        i=uid,
        n=plans[plan][0],
    )
