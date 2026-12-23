"""Isolated local benchmark. Run from backend with uv run python -m tests.benchmark."""

import asyncio
import json
import os
import secrets
import statistics
import sys
import time

os.environ.update(
    PYTHON_DOTENV_DISABLED="1",
    AUTH_SECRET=secrets.token_hex(32),
    PAGEWISE_DATABASE="postgresql+psycopg:///pagewise_test",
)
import httpx
import psutil
import websockets
from fastapi import Response

from app.db import engine, query, required
from app.modules import auth, chat, live


def report(name, samples):
    print(
        name,
        len(samples),
        "p95 ms",
        round(statistics.quantiles(samples, n=100, method="inclusive")[94], 2),
        flush=True,
    )


async def main():
    server = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--port",
        "18125",
        "--log-level",
        "error",
    )
    clients = []
    try:
        u = await required(
            "insert into users(name,email) values('Local Load',gen_random_uuid()::text) returning *"
        )
        response = Response()
        await auth.login(u, "", response)
        cookie = response.headers["set-cookie"].split(";")[0]
        origin = "http://localhost:3000"
        async with httpx.AsyncClient(
            base_url="http://127.0.0.1:18125",
            headers={"Origin": origin, "Cookie": cookie},
            timeout=30,
        ) as client:
            for _ in range(120):
                try:
                    if (await client.get("/api/health")).is_success:
                        break
                except httpx.ConnectError:
                    await asyncio.sleep(0.1)
            b = await required(
                "insert into bots(user_id,bot_name,widget_key,settings) values(:u,:n,:k,'{}') returning *",
                u=u["id"],
                n=secrets.token_hex(),
                k=secrets.token_hex(),
            )
            for url in ("/api/auth/get-session", "/api/bots"):
                samples = []
                for _ in range(51):
                    t = time.monotonic()
                    (await client.get(url)).raise_for_status()
                    samples.append((time.monotonic() - t) * 1000)
                report(url, samples[1:])

            source = await required(
                "insert into sources(bot_id,name,kind,status,active_version) values(:i,'Local','TXT','READY',1) returning id",
                i=b["id"],
            )
            vec = json.dumps([1.0] + [0.0] * 1535)
            await query(
                "insert into chunks select :i,1,n,'Sample','fixture',cast(:v as vector) from generate_series(1,100) n",
                i=source["id"],
                v=vec,
            )
            samples = []
            for _ in range(51):
                t = time.monotonic()
                rows = await query(
                    "select content from chunks where source_id=:s order by embedding <=> cast(:v as vector) limit 5",
                    s=source["id"],
                    v=vec,
                )
                assert len(rows) == 5
                samples.append((time.monotonic() - t) * 1000)
            report("vector query (100 rows)", samples[1:])

            async def stream(i):
                r = await client.post(
                    "/api/chat",
                    json=dict(botId=str(b["id"]), sessionId=str(i), message="Hello"),
                )
                assert "done" in r.text

            await asyncio.gather(*(stream(i) for i in range(20)))
            print("20 concurrent local greeting streams passed", flush=True)
            r = await required(
                "insert into rooms(bot_id,status) values(:b,'ACTIVE') returning id",
                b=b["id"],
            )
            rid = str(r["id"])

            async def connect():
                ws = await websockets.connect(
                    "ws://127.0.0.1:18125/api/live/ws", origin=origin, proxy=None
                )
                clients.append(ws)
                await ws.send(
                    json.dumps(
                        dict(
                            type="hello",
                            role="visitor",
                            botId=str(b["id"]),
                            roomId=rid,
                            credential=chat.ticket(b, rid),
                        )
                    )
                )
                assert json.loads(await ws.recv())["type"] == "hello-ok"

            process = psutil.Process(server.pid)
            process.cpu_percent()
            await asyncio.gather(*(connect() for _ in range(100)))
            samples = []
            for _ in range(5):
                t = time.monotonic()
                await live.action(rid, "messages", "OWNER", {"content": "test"})

                async def receive(ws, started=t):
                    assert json.loads(await ws.recv())["type"] == "message"
                    samples.append((time.monotonic() - started) * 1000)

                await asyncio.wait_for(
                    asyncio.gather(*(receive(ws) for ws in clients)), 15
                )
            report("100 WebSockets", samples)
            connections = await required(
                "select count(*) as n from pg_stat_activity where datname=current_database()"
            )
            print(
                "API CPU percent over socket test",
                process.cpu_percent(),
                "API RSS MiB",
                round(process.memory_info().rss / 2**20, 1),
                "test database connections at end",
                connections["n"],
            )
            await asyncio.gather(*(ws.close() for ws in clients))
            clients.clear()
            await query("delete from users where id=:i", i=u["id"])
    finally:
        await asyncio.gather(*(ws.close() for ws in clients))
        if server.returncode is None:
            server.terminate()
        await server.wait()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
