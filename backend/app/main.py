from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.db import one

app = FastAPI(title="BotWebAI")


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
