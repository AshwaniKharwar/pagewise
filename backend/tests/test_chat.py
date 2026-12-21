from app.db import one
from app.modules import chat, rag


async def test_exchange(client, bot, monkeypatch):
    payload = dict(botId=bot["id"], visitorToken="abc", sessionId="test")
    v = (await client.post("/api/chat/visitor/register", json=payload)).json()
    p = dict(**payload, message="question", visitorId=v["id"])
    assert (await client.post("/api/chat", json=p)).status_code == 401

    async def retrieve(*args):
        return ["test"]

    async def generate(*args):
        yield "Answer"

    async def voice(*args):
        return "question"

    monkeypatch.setattr(rag, "retrieve", retrieve)
    monkeypatch.setattr(chat, "generate", generate)
    monkeypatch.setattr(chat, "transcribe", voice)
    h = {"X-Visitor-Credential": v["credential"], "Idempotency-Key": "example"}
    for _ in range(2):
        r = await client.post("/api/chat", headers=h, json=p)
        assert "Answer" in r.text and "done" in r.text
    assert (await one("select count(*) from credits where bot_id=:i", i=bot["id"]))[
        "count"
    ] == 1
    p["audioData"] = "audio"
    h["Idempotency-Key"] = "other"
    assert (await client.post("/api/chat/voice", headers=h, json=p)).json()[
        "transcription"
    ] == "question"

    async def broken(*args):
        raise RuntimeError()

    monkeypatch.setattr(chat, "transcribe", broken)
    h["Idempotency-Key"] = "failure"
    assert (await client.post("/api/chat/voice", headers=h, json=p)).status_code == 502
    assert (await one("select count(*) from credits where bot_id=:i", i=bot["id"]))[
        "count"
    ] == 2
