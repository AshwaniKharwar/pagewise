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
                        "Cookie": "botweb_session=" + client.cookies["botweb_session"]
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
                    "-m",
                    "uvicorn",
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
            assert json.loads(await a.recv())["message"]["content"] == "Hello"
            await a.close()
            await b.close()
            assert (await client.get(path)).json()["messages"][0]["content"] == "Hello"
    finally:
        for s in servers:
            if s.returncode is None:
                s.terminate()
            await s.wait()
