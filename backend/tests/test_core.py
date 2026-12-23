from app.db import one


async def test_db(client):
    assert (await client.get("/api/health")).json()["healthy"]
    assert (
        await one("select current_database() as db, vector_dims('[1,2]'::vector) as n")
    ) == dict(db="pagewise_test", n=2)
