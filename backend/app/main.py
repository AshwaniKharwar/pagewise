import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from sqlalchemy.exc import DataError

from app.db import one
from app.modules import admin, auth, billing, bots, chat, knowledge, live, storage


@asynccontextmanager
async def lifespan(app):
    async with asyncio.TaskGroup() as tg:
        task = tg.create_task(live.listener())
        timer = None
        if os.getenv("PAGEWISE_WORKER_DEADLINES") != "1":
            timer = tg.create_task(live.deadlines())
        try:
            yield
        finally:
            if timer is not None:
                timer.cancel()
            task.cancel()


app = FastAPI(title="Pagewise", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_headers=["*"], allow_methods=["*"]
)
app.include_router(live.router)


@app.exception_handler(HTTPException)
async def failure(request, exc):
    if request.url.path.startswith("/api/auth/sign-in/"):
        return JSONResponse(
            {"code": "AUTH_ERROR", "message": exc.detail}, status_code=exc.status_code
        )
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


@app.exception_handler(DataError)
@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    if request.url.path == "/api/auth/otp/signup/resend":
        return JSONResponse({"error": "Restart signup"}, 404)
    if request.url.path.startswith("/api/auth/sign-in/"):
        return JSONResponse(
            {"code": "INVALID_REQUEST", "message": "Invalid request"}, 400
        )
    return JSONResponse({"error": "Invalid request"}, status_code=400)


@app.get("/api/health")
async def health():
    return await one("select true as healthy")


@app.middleware("http")
async def csrf(request, call_next):
    path = request.url.path
    if (
        request.method not in ("GET", "HEAD", "OPTIONS")
        and (
            path.startswith("/api/auth/")
            or any(name in request.cookies for name in auth.SESSION_COOKIES)
        )
        and request.headers.get("origin") != auth.origin
    ):
        return JSONResponse({"error": "Invalid origin"}, 403)
    response = await call_next(request)
    if request.method == "OPTIONS" and response.status_code == 200:
        return Response(
            status_code=204,
            headers={
                k: v
                for k, v in response.headers.items()
                if k.startswith("access-control-") or k == "vary"
            },
        )
    return response


app.include_router(auth.router)

app.include_router(bots.router)

app.include_router(storage.router)

app.include_router(knowledge.router)

app.include_router(chat.router)

app.include_router(billing.router)

app.include_router(admin.router)
