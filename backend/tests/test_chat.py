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


async def test_local_response(client, bot, monkeypatch):
    async def empty(*a):
        return []

    monkeypatch.setattr(rag, "retrieve", empty)
    p = dict(botId=bot["id"], sessionId="test")
    for msg in ("Hello", "Unknown fact"):
        r = await client.post("/api/chat", json=dict(**p, message=msg))
        assert "done" in r.text
    rows = (await client.get("/api/chat/" + bot["id"] + "?sessionId=test")).json()
    assert "contact" in rows[1]["aiResponse"]
    path = "/api/chat/admin/" + bot["id"]
    assert (await client.get(path)).json()["visitors"][0]["isLegacy"]
    assert (
        len((await client.get(path + "/visitors/legacy:test")).json()["conversations"])
        == 2
    )


async def test_provider_contract(client, bot, monkeypatch):
    from types import SimpleNamespace

    from google import genai

    calls = []

    class Fake:
        async def __aenter__(self):
            return SimpleNamespace(models=self)

        async def __aexit__(self, *args):
            pass

        async def generate_content_stream(self, **kw):
            calls.append(kw)

            async def stream():
                yield SimpleNamespace(text="Refunds", usage_metadata=None)

            return stream()

        async def generate_content(self, **kw):
            return SimpleNamespace(text="refund")

        async def embed_content(self, contents, **kw):
            return SimpleNamespace(
                embeddings=[SimpleNamespace(values=[1.0] * 1536) for _ in contents]
            )

    monkeypatch.setattr(genai, "Client", lambda: SimpleNamespace(aio=Fake()))
    await client.post(
        "/api/knowledge/upload",
        data={"botId": bot["id"]},
        files={"file": ("facts.txt", b"Refund available")},
    )
    r = await client.post(
        "/api/chat/voice", json=dict(botId=bot["id"], audioData="aGk=")
    )
    assert r.json()["response"] == "Refunds"
    assert "Refund available" in calls[0]["contents"]


def test_history_budget():
    import json

    turns = [
        dict(message="अच्छा", response="yes"),
        dict(message="old", response="x" * 5000),
    ]
    recent = chat.recent_context(turns, 100)
    assert len(recent.encode()) <= 100 and json.loads(recent) == turns[:1]


async def test_scoped_retrieval_and_fallback(client, bot, owner, monkeypatch):
    from app.db import query

    async def embed(texts, bot=None):
        def vector(t):
            terms = ("returns", "contact", "वापसी", "unknown")
            return [float(w in t.lower()) for w in terms] + [0.0] * 1532

        return [vector(t) for t in texts]

    monkeypatch.setattr(rag, "embed", embed)
    other = await one(
        "insert into bots(user_id,bot_name,settings,widget_key) values(:u,gen_random_uuid()::text,'{}',gen_random_uuid()::text) returning id",
        u=owner["id"],
    )
    for bid, terms in [
        (
            bot["id"],
            [
                "Returns within 30 days",
                "Contact us at support@example.com",
                "वापसी 30 दिन",
            ],
        ),
        (str(other["id"]), ["Returns within 99 days"]),
    ]:
        r = await client.post(
            "/api/knowledge/url/save-batch",
            json=dict(botId=bid, sources=[dict(name=t, content=t) for t in terms]),
        )
        assert all(s["success"] for s in r.json()["syncResults"])
    for question, answer in [
        ("returns", "30 days"),
        ("contact", "support@example.com"),
        ("वापसी", "30 दिन"),
    ]:
        hits = await rag.retrieve(bot["id"], question)
        assert len(hits) == 1 and answer in hits[0]
    assert await rag.retrieve(bot["id"], "unknown") == []
    monkeypatch.setenv("EMBEDDING_MODEL", "changed")
    assert await rag.retrieve(bot["id"], "returns") == []
    contacts = [dict(type="EMAIL", value="support@example.com")]
    await client.put("/api/bots/" + bot["id"], json=dict(fallbackContacts=contacts))

    async def voice(*args):
        return "unknown"

    monkeypatch.setattr(chat, "transcribe", voice)
    p = dict(botId=bot["id"], audioData="sample", requestId="same")
    for _ in range(2):
        result = await client.post("/api/chat/voice", json=p)
        assert result.json()["fallbackContacts"] == contacts
    assert len(await query("select * from credits where bot_id=:b", b=bot["id"])) == 1


async def test_dimension_validation(monkeypatch):
    from types import SimpleNamespace

    import openai
    import pytest

    class Provider:
        async def __aenter__(self):
            return SimpleNamespace(embeddings=self)

        async def __aexit__(self, *args):
            pass

        async def create(self, **kw):
            assert kw["dimensions"] == 1536
            return SimpleNamespace(data=[SimpleNamespace(embedding=[1.0])])

    monkeypatch.setenv("EMBEDDING_PROVIDER", "openai")
    monkeypatch.setattr(openai, "AsyncOpenAI", Provider)
    with pytest.raises(ValueError, match="dimension"):
        await rag.embed(["query"])
