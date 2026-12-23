import asyncio
import json
import sys
from datetime import datetime, timezone

import websockets

from app.modules import plans


async def test_live(client, bot, monkeypatch):
    async def pro(*a):
        return "PRO", datetime.now(timezone.utc)

    monkeypatch.setattr(plans, "allowance", pro)
    await client.put("/api/bots/" + bot["id"], json=dict(humanChatEnabled=True))
    owner = (await client.get("/api/live/owner-token")).json()["bots"][0]
    r = (
        await client.post(
            "/api/live/rooms", json=dict(botId=bot["id"], sessionId="example")
        )
    ).json()
    assert r["status"] == "WAITING"
    path = "/api/live/rooms/" + r["id"]
    assert (await client.post(path + "/accept")).is_success
    assert (await client.post(path + "/accept")).status_code == 409
    assert (
        await client.post(
            path + "/accept", headers={"X-Room-Credential": r["credential"]}
        )
    ).status_code == 403
    servers = []

    async def ws(port):
        for _ in range(100):
            try:
                return await websockets.connect(
                    f"ws://127.0.0.1:{port}/api/live/ws",
                    origin="http://localhost:3000",
                    additional_headers={
                        "Cookie": "pagewise_session="
                        + client.cookies["pagewise_session"]
                    }
                    if port == 18121
                    else {},
                    proxy=None,
                )
            except OSError:
                await asyncio.sleep(0.1)
        raise RuntimeError("Server unavailable")

    try:
        for port in (18121, 18122):
            servers.append(
                await asyncio.create_subprocess_exec(
                    sys.executable,
                    "-c",
                    "import uvicorn,asyncio; from app.modules import live; "
                    + (
                        "live.listener=lambda: asyncio.sleep(60); "
                        if port == 18121
                        else ""
                    )
                    + "uvicorn.main()",
                    "app.main:app",
                    "--port",
                    str(port),
                    "--log-level",
                    "error",
                )
            )
        a, b = await asyncio.gather(ws(18121), ws(18122))
        async with asyncio.timeout(10):
            for w, role in ((a, "owner"), (b, "visitor")):
                await w.send(
                    json.dumps(
                        dict(
                            type="hello",
                            role=role,
                            botId=bot["id"],
                            roomId=r["id"],
                            token=owner["token"],
                            credential=r["credential"],
                        )
                    )
                )
                assert json.loads(await w.recv())["type"] == "hello-ok"
            await b.send(
                json.dumps(dict(type="message", roomId=r["id"], content="Hello"))
            )
            received = json.loads(await a.recv())
            assert received["message"]["content"] == "Hello"
            await a.close()
            await b.send(
                json.dumps(dict(type="message", roomId=r["id"], content="Missed"))
            )
            for _ in range(2):
                await b.recv()
            a = await ws(18121)
            await a.send(
                json.dumps(
                    dict(
                        type="hello",
                        role="owner",
                        botId=bot["id"],
                        token=owner["token"],
                        cursor=received["cursor"],
                    )
                )
            )
            assert json.loads(await a.recv())["type"] == "hello-ok"
            assert json.loads(await a.recv())["message"]["content"] == "Missed"
            await a.close()
            await b.close()
            assert (await client.get(path)).json()["messages"][0]["content"] == "Hello"
    finally:
        for s in servers:
            if s.returncode is None:
                s.terminate()
            await s.wait()


async def test_room_lifecycle(client, bot, monkeypatch):
    from app.db import query

    cfg = "/api/widget/config/" + bot["botName"]
    assert not (await client.get(cfg)).json()["liveChatAvailable"]

    async def pro(*a):
        return "PRO", datetime.now(timezone.utc)

    monkeypatch.setattr(plans, "allowance", pro)
    await client.put(
        "/api/bots/" + bot["id"],
        json={"humanChatEnabled": True, "allowedOrigin": "https://example.com"},
    )
    assert (
        await client.get(cfg, headers={"Origin": "https://wrong.example"})
    ).status_code == 403
    assert (
        await client.get(
            cfg,
            headers={
                "Origin": "https://example.com",
                "X-Widget-Api-Key": bot["widgetApiKey"],
            },
        )
    ).json()["liveChatAvailable"]
    rooms = "/api/live/rooms"
    for expire in (True, False):
        r = (await client.post(rooms, json={"botId": bot["id"]})).json()
        path = rooms + "/" + r["id"]
        h = {"X-Room-Credential": r["credential"]}
        if expire:
            unrelated = r["credential"]
            await query("update rooms set expires=now() where id=:i", i=r["id"])
            assert (await client.get(path, headers=h)).json()["room"][
                "status"
            ] == "EXPIRED"
            assert (await client.post(path + "/accept")).status_code == 409
            continue
        assert (
            await client.get(path, headers={"X-Room-Credential": unrelated})
        ).status_code == 401
        assert (await client.post(path + "/accept")).is_success
        assert (
            await client.post(path + "/typing", headers=h, json={"isTyping": True})
        ).is_success
        assert (await client.get(path)).json()["typing"]["visitor"]
        assert (
            await client.post(path + "/messages", headers=h, json={"content": "Hello"})
        ).status_code == 201
        assert (await client.post(path + "/expire")).is_success
        assert (
            await client.post(path + "/messages", headers=h, json={"content": "Late"})
        ).status_code == 409


async def test_unattended_deadline(client, bot, monkeypatch):
    from contextlib import suppress

    from app.db import one
    from app.modules import live

    async def pro(*args):
        return "PRO", datetime.now(timezone.utc)

    monkeypatch.setattr(plans, "allowance", pro)
    await client.put("/api/bots/" + bot["id"], json=dict(humanChatEnabled=True))
    room = (await client.post("/api/live/rooms", json=dict(botId=bot["id"]))).json()
    assert (
        datetime.fromisoformat(room["expiresAt"])
        - datetime.fromisoformat(room["createdAt"])
    ).total_seconds() == 30
    timer = asyncio.create_task(live.deadlines())
    try:
        async with asyncio.timeout(35):
            while not await one(  # noqa: ASYNC110 - observe the committed PostgreSQL event independently
                "select id from events where room_id=:r and payload->>'type'='expired'",
                r=room["id"],
            ):
                await asyncio.sleep(0.5)
    finally:
        timer.cancel()
        with suppress(asyncio.CancelledError):
            await timer
    assert (await one("select status from rooms where id=:i", i=room["id"]))[
        "status"
    ] == "EXPIRED"
    assert (
        '"done"'
        in (
            await client.post(
                "/api/chat",
                json=dict(botId=bot["id"], message="Hello", sessionId=room["id"]),
            )
        ).text
    )
