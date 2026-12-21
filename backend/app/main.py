import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.db import one
from app.modules import live


@asynccontextmanager
async def lifespan(app):
    async with asyncio.TaskGroup() as tg:
        task = tg.create_task(live.listener())
        try:
            yield
        finally:
            task.cancel()


app = FastAPI(title="BotWebAI", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_headers=["*"], allow_methods=["*"]
)
app.include_router(live.router)


@app.exception_handler(HTTPException)
async def failure(request, exc):
    return JSONResponse(
        {"error": exc.detail, "message": exc.detail}, status_code=exc.status_code
    )


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"error": "Invalid request"}, status_code=400)


@app.get("/api/health")
async def health():
    return await one("select true as healthy")


from app.modules import auth


@app.middleware("http")
async def csrf(request, call_next):
    path = request.url.path
    if (
        request.method not in ("GET", "HEAD", "OPTIONS")
        and (path.startswith("/api/auth/") or "botweb_session" in request.cookies)
        and request.headers.get("origin") != auth.origin
    ):
        return JSONResponse({"error": "Invalid origin"}, 403)
    return await call_next(request)


app.include_router(auth.router)
from app.modules import bots

app.include_router(bots.router)
from app.modules import storage

app.include_router(storage.router)
from app.modules import knowledge

app.include_router(knowledge.router)
from app.modules import chat

app.include_router(chat.router)
from app.modules import billing

app.include_router(billing.router)
