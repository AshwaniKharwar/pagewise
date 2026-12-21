import asyncio
import os
import re
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse

from app.db import one, query
from app.modules.auth import origin, user

router = APIRouter(prefix="/api")
root = Path(".storage/files")


def base():
    return os.getenv("R2_PUBLIC_URL", origin + "/api/files").rstrip("/")


def operation(kind, key, public, data=None, mime="application/octet-stream"):
    if not re.fullmatch(r"[a-z0-9/-]+\.[a-z0-9]+", key):
        raise ValueError("Invalid key")
    if os.getenv("R2_ENDPOINT"):
        import boto3

        s = boto3.client(
            "s3",
            endpoint_url=os.environ["R2_ENDPOINT"],
            aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
            aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
            region_name="auto",
        )
        args = dict(
            Bucket=os.environ["R2_PUBLIC_BUCKET" if public else "R2_PRIVATE_BUCKET"],
            Key=key,
        )
        if kind == "read":
            return s.get_object(**args)["Body"].read()
        if kind == "put":
            return s.put_object(**args, Body=data, ContentType=mime)
        return s.delete_object(**args)
    path = root / ("public" if public else "private") / key
    if kind == "read":
        return path.read_bytes()
    if kind == "put":
        path.parent.mkdir(parents=True, exist_ok=True)
        return path.write_bytes(data)
    path.unlink(missing_ok=True)


async def put(owner, data, ext, public=False, mime="application/octet-stream"):
    key = f"{'widget-logos' if public else 'documents'}/{owner}/{secrets.token_hex(16)}.{ext}"
    await query("insert into objects values(:k,:u,:p,false)", k=key, u=owner, p=public)
    try:
        await asyncio.to_thread(operation, "put", key, public, data, mime)
    except Exception:
        await query("update objects set deleting=true where key=:k", k=key)
        raise
    return key


async def remove(key):
    obj = await one(
        "update objects set deleting=true where key=:k returning public", k=key
    )
    if obj:
        await asyncio.to_thread(operation, "delete", key, obj["public"])
        await query("delete from objects where key=:k", k=key)


@router.get("/files/{key:path}")
async def serve(key: str):
    if os.getenv("R2_ENDPOINT") or not await one(
        "select key from objects where key=:k and public and not deleting", k=key
    ):
        raise HTTPException(404, "Unknown asset")
    return FileResponse(
        root / "public" / key, headers={"X-Content-Type-Options": "nosniff"}
    )


@router.post("/avatar/upload")
async def upload(request: Request, filename: str, u=Depends(user)):
    mime = request.headers.get("content-type", "")
    ext = {
        "image/png": "png",
        "image/jpeg": "jpg",
        "image/gif": "gif",
        "image/webp": "webp",
    }.get(mime)
    if not ext:
        raise HTTPException(400, "Unsupported image")
    buf = bytearray()
    async for block in request.stream():
        buf.extend(block)
        if len(buf) > 2097152:
            raise HTTPException(400, "Max 2 MiB")
    if not buf:
        raise HTTPException(400, "Empty upload")
    key = await put(u["id"], bytes(buf), ext, True, mime)
    return dict(url=base() + "/" + key, pathname=key, contentType=mime)


@router.delete("/avatar")
async def delete(body: dict, u=Depends(user)):
    url = body.get("url", "")
    if not url.startswith(base() + "/widget-logos/"):
        raise HTTPException(400, "Unknown URL")
    key = url[len(base()) + 1 :]
    if not await one(
        "select key from objects where key=:k and public and owner=:i", k=key, i=u["id"]
    ):
        raise HTTPException(403, "Forbidden")
    await remove(key)
    return {"success": True}
