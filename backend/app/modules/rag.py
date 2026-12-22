import asyncio
import io
import json
import os
import re
import time

from app.db import engine, one, query, required
from app.modules import storage, usage

PIPELINE = "recursive-1000-150-v2"


def model():
    return (
        os.getenv("EMBEDDING_PROVIDER", "gemini")
        + ":"
        + os.getenv(
            "EMBEDDING_MODEL",
            "text-embedding-3-small"
            if os.getenv("EMBEDDING_PROVIDER") == "openai"
            else "gemini-embedding-001",
        )
    )


async def embed(texts, bot=None):
    started = time.monotonic()
    provider, name = model().split(":", 1)
    if provider == "openai":
        from openai import AsyncOpenAI

        async with AsyncOpenAI() as ai:
            result = await ai.embeddings.create(
                input=texts, model=name, dimensions=1536
            )
            vectors = [x.embedding for x in result.data]
    else:
        from google import genai

        async with genai.Client().aio as ai:
            result = await ai.models.embed_content(
                model=name, contents=texts, config={"output_dimensionality": 1536}
            )
            vectors = [x.values or [] for x in (result.embeddings or [])]
    if len(vectors) != len(texts) or any(len(v) != 1536 for v in vectors):
        raise ValueError("Embedding dimension mismatch")
    if bot:
        await usage.record(
            bot,
            "embedding",
            model(),
            started,
            getattr(result, "usage_metadata", None) or getattr(result, "usage", None),
            items=len(texts),
        )
    return vectors


def extract(kind, data):
    if kind == "PDF":
        from pypdf import PdfReader

        return "\f".join(
            p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages
        )
    if kind == "DOCX":
        from docx import Document

        return "\n".join(p.text for p in Document(io.BytesIO(data)).paragraphs)
    return data.decode("utf-8-sig")


async def enqueue(c, sid, v):
    return await required(
        "insert into jobs(source_id,version) values(:i,:v) returning id", c, i=sid, v=v
    )


async def claim(sid=None):
    async with engine.begin() as c:
        job = await one(
            """update jobs set attempts=attempts+1,lease=gen_random_uuid(),due=now()+interval '5 minutes'
        where id=(select id from jobs where due<=now() and source_id=coalesce(cast(:i as uuid),source_id) order by due limit 1 for update skip locked) returning *""",
            c,
            i=sid,
        )
        if not job:
            return
        source = await one(
            "update sources set status='PROCESSING' where id=:i and version=:v returning *",
            c,
            i=job["source_id"],
            v=job["version"],
        )
        if source:
            return job, source
        await query("delete from jobs where id=:i", c, i=job["id"])


async def process(sid=None):
    pair = await claim(sid)
    if not pair:
        return False
    job, s = pair
    started = time.monotonic()
    args = dict(i=s["id"], v=s["version"], l=job["lease"])
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        content = s["content"]
        if s["object_key"]:
            data = await asyncio.to_thread(
                storage.operation, "read", s["object_key"], False
            )
            content = await asyncio.to_thread(extract, s["kind"], data)
        splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
        pieces = []
        metadata = []
        pages = content.split("\f") if s["kind"] == "PDF" else [content]
        for page, text in enumerate(pages, 1):
            sections = (
                re.split(r"(?m)(?=^#{1,6} )", text) if s["kind"] == "MD" else [text]
            )
            for section in sections:
                heading = (
                    section.split("\n", 1)[0].lstrip("# ").strip()
                    if section.startswith("#")
                    else None
                )
                for piece in splitter.split_text(section):
                    pieces.append(piece)
                    metadata.append((page if s["kind"] == "PDF" else None, heading))
        if not pieces:
            raise ValueError("Empty document")
        vectors = []
        for i in range(0, len(pieces), 32):
            vectors.extend(await embed(pieces[i : i + 32], s["bot_id"]))
        async with engine.begin() as c:
            if not await one(
                "delete from jobs where source_id=:i and lease=:l returning id",
                c,
                **args,
            ):
                return True
            if not await one(
                "update sources set status='READY',pipeline=:pipeline,content=:t,active_version=:v where id=:i and version=:v returning id",
                c,
                t=content,
                pipeline=PIPELINE,
                **args,
            ):
                return True
            await query("delete from chunks where source_id=:i", c, **args)
            for i, (piece, vec) in enumerate(zip(pieces, vectors, strict=True)):
                await query(
                    "insert into chunks values(:i,:v,:n,:t,:m,cast(:vec as vector),:page,:heading)",
                    c,
                    n=i,
                    page=metadata[i][0],
                    heading=metadata[i][1],
                    t=piece,
                    m=model(),
                    vec=json.dumps(vec, allow_nan=False),
                    **args,
                )
    except Exception as error:
        await usage.record(
            s["bot_id"], "index-error", model(), started, attempt=job["attempts"]
        )
        retry = job["attempts"] < 3 and not isinstance(error, ValueError)
        async with engine.begin() as c:
            sql = (
                "update jobs set due=now()+make_interval(secs=>:seconds),lease=null"
                if retry
                else "delete from jobs"
            )
            if await one(
                sql + " where source_id=:i and lease=:l returning id",
                c,
                seconds=10 ** job["attempts"],
                **args,
            ):
                await query(
                    "update sources set status=:s where id=:i and version=:v",
                    c,
                    s="RETRYING" if retry else "FAILED",
                    **args,
                )
    return True


async def retrieve(bot, text):
    if not await one(
        "select 1 from sources where bot_id=:b and active_version is not null limit 1",
        b=bot,
    ):
        return []

    lexical = """select c.content,ts_rank(to_tsvector('simple',c.content),plainto_tsquery('simple',:q)) as score
    from chunks c join sources s on s.id=c.source_id and c.version=s.active_version
    where s.bot_id=:b and c.model=:m and to_tsvector('simple',c.content) @@ plainto_tsquery('simple',:q) order by score desc limit 5"""

    async def semantic():
        vec = (await embed([text], bot))[0]
        return await query(
            """select c.content,1-(embedding <=> cast(:v as vector)) as score from chunks c
        join sources s on s.id=c.source_id and c.version=s.active_version where s.bot_id=:b and model=:m
        order by embedding <=> cast(:v as vector) limit 5""",
            v=json.dumps(vec),
            b=bot,
            m=model(),
        )

    searches = [semantic(), query(lexical, b=bot, m=model(), q=text)]
    if re.search(r"contact|support|reach|email", text, re.I):
        searches.append(query(lexical, b=bot, m=model(), q="contact"))
    results = await asyncio.gather(*searches, return_exceptions=True)
    scores = {}
    if all(isinstance(group, BaseException) for group in results):
        raise RuntimeError("Search unavailable")
    for i, group in enumerate(results):
        if isinstance(group, BaseException):
            continue
        for rank, item in enumerate(group):
            if i == 0 and item["score"] < 0.5:
                continue
            t = item["content"]
            scores[t] = scores.get(t, 0) + 1 / (rank + 1)
    return sorted(scores, key=scores.__getitem__, reverse=True)[:5]
