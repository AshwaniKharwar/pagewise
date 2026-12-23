import os

from psycopg.types.json import Jsonb
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

url = (
    os.getenv("PAGEWISE_DATABASE")
    or os.getenv("BOTWEB_DATABASE")
    or "postgresql+psycopg:///pagewise_dev"
)
engine = (
    create_async_engine(url, poolclass=NullPool)
    if os.getenv("PAGEWISE_TEST") or os.getenv("BOTWEB_TEST")
    else create_async_engine(url, pool_pre_ping=True)
)


async def query(sql, conn=None, **params):
    if conn is None:
        async with engine.begin() as c:
            return await query(sql, c, **params)
    result = await conn.execute(
        text(sql),
        {k: Jsonb(v) if isinstance(v, dict) else v for k, v in params.items()},
    )
    return [dict(r) for r in result.mappings()] if result.returns_rows else []


async def one(sql, conn=None, **params):
    rows = await query(sql, conn, **params)
    return rows[0] if rows else None


async def required(sql, conn=None, **params):
    row = await one(sql, conn, **params)
    if row is None:
        raise LookupError("Database operation returned no record")
    return row
