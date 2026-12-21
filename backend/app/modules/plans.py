from app.db import one

plans = {"FREE": (1, 100, 0), "STARTER": (1, 1000, 999), "PRO": (2, 2500, 1999)}


async def allowance(uid, c=None):
    row = await one(
        """select max(t) as start from users u, lateral generate_series(u.created_at,now(), interval '1 month') t where u.id=:i""",
        c,
        i=uid,
    )
    return "FREE", row["start"]
