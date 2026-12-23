async def test_bots(client, bot):
    path = "/api/bots/" + bot["id"]
    assert (await client.post("/api/bots", json=bot)).status_code == 409
    assert (
        await client.post("/api/bots", json=dict(name="Other", botName="other-bot"))
    ).status_code == 403
    assert (await client.put(path, json=dict(name="Edited"))).json()["name"] == "Edited"
    assert (await client.post(path + "/api-key/regenerate")).json()[
        "widgetApiKey"
    ] != bot["widgetApiKey"]
    assert (await client.delete(path)).is_success
    assert (await client.get(path)).status_code == 404


async def test_files(client, owner):
    url = "/api/avatar/upload?filename=image.png"
    h = {"Content-Type": "image/png"}
    assert (
        await client.post(url, content=b"x" * 2097153, headers=h)
    ).status_code == 400
    link = (await client.post(url, content=b"png", headers=h)).json()
    assert (await client.get(link["url"])).content == b"png"
    await client.request("DELETE", "/api/avatar", json=link)
    assert (await client.get(link["url"])).status_code == 404


async def test_storage_boundaries(monkeypatch, owner):
    import io

    import boto3

    from app.modules import storage

    files = {}

    class Store:
        def put_object(self, Bucket, Key, Body, **kw):
            files[(Bucket, Key)] = Body

        def get_object(self, Bucket, Key):
            return {"Body": io.BytesIO(files[(Bucket, Key)])}

        def delete_object(self, Bucket, Key):
            del files[(Bucket, Key)]

    monkeypatch.setattr(boto3, "client", lambda *a, **k: Store())
    for name in (
        "ENDPOINT",
        "SECRET_ACCESS_KEY",
        "ACCESS_KEY_ID",
        "PUBLIC_BUCKET",
        "PRIVATE_BUCKET",
    ):
        monkeypatch.setenv("R2_" + name, name)
    key = await storage.put(owner["id"], b"doc", "txt")
    assert ("PRIVATE_BUCKET", key) in files
    assert storage.operation("read", key, False) == b"doc"
    await storage.remove(key)
    assert not files


async def test_ownership(client, bot):
    from app.db import query

    path = "/api/bots/" + bot["id"]
    assert not (
        await client.get("/api/bots/check-name/" + bot["botName"].upper())
    ).json()["available"]
    assert (await client.get("/api/bots/api-keys")).json()[0]["widgetApiKey"] == bot[
        "widgetApiKey"
    ]
    await query(
        """with other as (insert into users(name,email)
        values('Other',gen_random_uuid()::text || '@example.com') returning id)
        update bots set user_id=(select id from other) where id=:b""",
        b=bot["id"],
    )
    assert (await client.get(path)).status_code == 404


async def test_embed_permissions(client, bot):
    path = "/api/bots/" + bot["id"]
    allowed = "https://shop.example"
    response = await client.put(
        path, json={"allowedOrigin": allowed + ", https://help.example/"}
    )
    assert response.is_success
    session = client.cookies["pagewise_session"]
    client.cookies.clear()
    headers = {"Origin": allowed, "X-Widget-Api-Key": bot["widgetApiKey"]}
    config = "/api/widget/config/" + bot["botName"]
    assert (await client.get(config, headers=headers)).is_success
    assert (
        await client.get(config, headers={**headers, "Origin": "https://other.example"})
    ).status_code == 403
    assert (await client.get(config, headers={"Origin": allowed})).status_code == 401
    registered = await client.post(
        "/api/chat/visitor/register",
        json={"botId": bot["id"], "visitorToken": "sample"},
        headers=headers,
    )
    visitor = registered.json()
    history = "/api/chat/" + bot["id"] + "?visitorId=" + visitor["id"]
    headers["X-Visitor-Credential"] = visitor["credential"]
    assert (await client.get(history, headers=headers)).json() == []
    client.cookies.set("pagewise_session", session)
    rotated = await client.post(path + "/api-key/regenerate")
    client.cookies.clear()
    assert (await client.get(config, headers=headers)).status_code == 401
    headers["X-Widget-Api-Key"] = rotated.json()["widgetApiKey"]
    assert (await client.get(history, headers=headers)).status_code == 401


async def test_legacy_widget_alias_preserves_the_bot_and_key(client, bot):
    from app.db import query

    alias = "bot-web-ai"
    path = "/api/widget/config/"
    await query(
        "insert into bot_aliases (slug, bot_id) values (:n, :i)", n=alias, i=bot["id"]
    )
    try:
        origin = "https://shop.example"
        update = await client.put(
            "/api/bots/" + bot["id"], json={"allowedOrigin": origin}
        )
        assert update.is_success
        client.cookies.clear()
        headers = {"Origin": origin, "X-Widget-Api-Key": bot["widgetApiKey"]}
        old = await client.get(path + alias, headers=headers)
        new = await client.get(path + bot["botName"], headers=headers)
        assert old.is_success and new.is_success
        assert old.json() == new.json()
        assert old.json()["id"] == bot["id"]
        assert old.json()["storageSlug"] == alias
        assert (
            await client.get(path + alias, headers={"Origin": origin})
        ).status_code == 401
        assert not (await client.get("/api/bots/check-name/" + alias)).json()[
            "available"
        ]
    finally:
        await query("delete from bot_aliases where slug=:n", n=alias)
