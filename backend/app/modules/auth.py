import asyncio
import base64
import hashlib
import hmac
import logging
import os
import re
import secrets
from email.headerregistry import Address
from email.message import EmailMessage
from email.utils import parseaddr

import aiosmtplib
import pyotp
from cryptography.fernet import Fernet
from fastapi import APIRouter, HTTPException, Request, Response
from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr
from pyotp.totp import TOTP
from starlette.requests import HTTPConnection

from app.db import engine, one, query, required

router = APIRouter(prefix="/api/auth")
logger = logging.getLogger(__name__)
passwords = PasswordHash.recommended()
key = os.getenv("AUTH_SECRET", "").encode()
origin = os.getenv("APP_URL", "http://localhost:3000")
SESSION_COOKIE = "pagewise_session"
LEGACY_SESSION_COOKIE = "botweb_session"
SESSION_COOKIES = (SESSION_COOKIE, LEGACY_SESSION_COOKIE)


def digest(s):
    if len(key) < 32:
        raise HTTPException(503, "Configure AUTH_SECRET")
    return hmac.new(key, s.encode(), hashlib.sha256).hexdigest()


def cipher():
    return Fernet(base64.urlsafe_b64encode(bytes.fromhex(digest("totp"))))


async def audit(event, actor=None, target=None, c=None):
    await query(
        "insert into audit(event,actor,target) values(:e,:a,:t)",
        c,
        e=event,
        a=actor,
        t=str(target or ""),
    )


async def limit(k, n, seconds=3600):
    row = await required(
        """insert into counters values(:k,1,now()+make_interval(secs=>:s))
    on conflict(key) do update set count=case when counters.expires<=now() then 1 else counters.count+1 end,
    expires=case when counters.expires<=now() then excluded.expires else counters.expires end returning count""",
        k=k,
        s=seconds,
    )
    if row["count"] > n:
        raise HTTPException(429, "Please try again later")


async def mail(to, subject, body):
    msg = EmailMessage()
    msg["To"] = to
    sender = os.getenv("SMTP_FROM", "local@localhost")
    display_name, address = parseaddr(sender)
    pagewise_name = re.sub(
        r"\bbot[ ._-]*web[ ._-]*ai\b", "Pagewise", display_name, flags=re.I
    )
    msg["From"] = (
        str(Address(pagewise_name, addr_spec=address))
        if pagewise_name != display_name
        else sender
    )
    msg["Subject"] = subject
    msg.set_content(body)
    if not os.getenv("SMTP_HOST"):
        if os.getenv("LOCAL_MAIL") == "1":
            from pathlib import Path

            box = Path(".storage/mail")
            await asyncio.to_thread(box.mkdir, mode=0o700, parents=True, exist_ok=True)
            with (box / secrets.token_hex()).open("x") as f:
                os.fchmod(f.fileno(), 0o600)
                f.write(str(msg))
            return
        raise HTTPException(503, "Configure SMTP")
    username = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    delivery_error = "Email delivery is unavailable. Please try again later."
    if bool(username) != bool(password):
        logger.error("SMTP_USER and SMTP_PASSWORD must be configured together")
        raise HTTPException(503, delivery_error)
    port = int(os.getenv("SMTP_PORT", "587"))
    try:
        await aiosmtplib.send(
            msg,
            hostname=os.environ["SMTP_HOST"],
            port=port,
            username=username or None,
            password=password or None,
            use_tls=port == 465,
            start_tls=port != 465,
        )
    except aiosmtplib.SMTPException as exc:
        logger.warning("SMTP delivery failed (%s)", type(exc).__name__)
        raise HTTPException(503, delivery_error) from exc


class Credentials(BaseModel):
    email: EmailStr
    password: str = ""
    name: str = ""
    otp: str = ""
    factor: str = ""


async def hashed(password):
    if not 8 <= len(password) <= 256:
        raise HTTPException(400, "Use 8–256 characters")
    return await asyncio.to_thread(passwords.hash, password)


async def issue(req, p, purpose, resend=False):
    email = p.email.lower()
    await limit("otp-ip:" + req.client.host, 30)
    await limit("otp:" + email, 5)
    await limit("wait:" + email, 1, 60)
    code = f"{secrets.randbelow(1000000):06}"
    data = {}
    if resend:
        pending = await one(
            "select data from codes where email=:e and purpose='signup' and created_at>now()-interval '10 minutes'",
            e=email,
        )
        if not pending:
            raise HTTPException(404, "Restart signup")
        data = pending["data"]
    elif purpose == "signup":
        if not p.name.strip():
            raise HTTPException(400, "Name required")
        if await one("select id from users where email=:e", e=email):
            raise HTTPException(409, "Account exists")
        data = dict(name=p.name.strip(), password=await hashed(p.password))
    elif not await one("select id from users where email=:e", e=email):
        return {"success": True}
    await query(
        """insert into codes(email,purpose,digest,data) values(:e,:p,:d,:v)
    on conflict(email,purpose) do update set digest=excluded.digest,data=excluded.data,created_at=now(),attempts=0""",
        e=email,
        p=purpose,
        d=digest(email + purpose + code),
        v=data,
    )
    await mail(
        email,
        "Pagewise verification",
        f"Your code is {code}. It expires in 10 minutes.",
    )
    return dict(success=True, email=email)


@router.post("/otp/signup/request")
async def signup(p: Credentials, request: Request):
    return await issue(request, p, "signup")


@router.post("/otp/signup/resend")
async def resend(p: Credentials, request: Request):
    return await issue(request, p, "signup", True)


@router.post("/email-otp/request-password-reset")
async def reset_request(p: Credentials, request: Request):
    return await issue(request, p, "reset")


def role(email):
    return "SUPER_ADMIN" if email == os.getenv("ADMIN_EMAIL", "").lower() else "USER"


@router.post("/otp/signup/verify")
@router.post("/email-otp/reset-password")
async def verify(p: Credentials, request: Request):
    purpose = "signup" if request.url.path.endswith("verify") else "reset"
    email = p.email.lower()
    async with engine.begin() as c:
        code = await one(
            """update codes set attempts=attempts+1 where email=:e and purpose=:p and attempts<5 and created_at>now()-interval '10 minutes' returning *""",
            c,
            e=email,
            p=purpose,
        )
        if code and hmac.compare_digest(
            digest(email + purpose + p.otp), code["digest"]
        ):
            await query(
                "delete from codes where email=:e and purpose=:p", c, e=email, p=purpose
            )
            if purpose == "signup":
                u = await one(
                    "insert into users(email,name,password,role) values(:e,:name,:password,:r) on conflict do nothing returning *",
                    c,
                    e=email,
                    r=role(email),
                    **code["data"],
                )
                if not u:
                    raise HTTPException(409, "Account exists")
            else:
                u = await required(
                    "update users set password=:p where email=:e returning *",
                    c,
                    e=email,
                    p=await hashed(p.password),
                )
                await query("delete from sessions where user_id=:u", c, u=u["id"])
            await audit(purpose, u["id"], c=c)
            return dict(success=True, email=email, name=u["name"])
    raise HTTPException(400, "Invalid or expired code")


def public(u):
    return dict(
        id=u["id"],
        email=u["email"],
        name=u["name"],
        role=u["role"],
        emailVerified=True,
        createdAt=u["created_at"],
        image=None,
    )


async def current(request: HTTPConnection):
    token = request.cookies.get(SESSION_COOKIE) or request.cookies.get(
        LEGACY_SESSION_COOKIE
    )
    if not token:
        return None
    return await one(
        """update sessions s set seen=now() from users u where s.user_id=u.id and s.token=:t
    and not u.suspended and s.seen>now()-interval '7 days' and s.created_at>now()-interval '30 days'
    returning u.*,s.id as sid""",
        t=digest(token),
    )


async def user(request: Request):
    u = await current(request)
    if not u:
        raise HTTPException(401, "Unauthorized")
    return u


@router.get("/get-session")
async def session(request: Request, response: Response):
    u = await current(request)
    if not u:
        return None
    legacy_token = request.cookies.get(LEGACY_SESSION_COOKIE)
    if legacy_token and not request.cookies.get(SESSION_COOKIE):
        set_session_cookie(response, legacy_token)
    return dict(user=public(u), session=dict(id=u["sid"], userId=u["id"]))


@router.post("/sign-out")
async def logout(request: Request, response: Response):
    tokens = [
        digest(request.cookies[name])
        for name in SESSION_COOKIES
        if request.cookies.get(name)
    ]
    if tokens:
        await query("delete from sessions where token=any(:tokens)", tokens=tokens)
    for name in SESSION_COOKIES:
        response.delete_cookie(name)
    return {"success": True}


def set_session_cookie(response: Response, token: str):
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=2592000,
        httponly=True,
        secure=origin.startswith("https:"),
        samesite="lax",
    )


async def login(u, factor, response):
    if not u or u["suspended"]:
        raise HTTPException(401, "Invalid login")
    if u["role"] != "USER":
        if not u["mfa"]:
            secret = pyotp.random_base32()
            await query(
                "update users set mfa=:s where id=:i and mfa is null",
                s=cipher().encrypt(secret.encode()).decode(),
                i=u["id"],
            )
            u = await required("select * from users where id=:i", i=u["id"])
        secret = cipher().decrypt(u["mfa"].encode()).decode()
        if not factor:
            return dict(challenge=True, setup=secret if u["recovery"] is None else None)
        await limit("factor:" + str(u["id"]), 10, 300)
        if not TOTP(secret).verify(factor):
            if not await one(
                """update users set recovery=recovery - cast(:d as text) where id=:i and recovery ? :d returning id""",
                d=digest(factor),
                i=u["id"],
            ):
                raise HTTPException(401, "Invalid second factor")
        elif u["recovery"] is None:
            codes = [secrets.token_hex(8) for _ in range(8)]
            if await one(
                "update users set recovery=:r where id=:i and recovery is null returning id",
                r={digest(x): True for x in codes},
                i=u["id"],
            ):
                response.headers["X-Recovery-Codes"] = ",".join(codes)
    token = secrets.token_urlsafe(32)
    await query(
        "insert into sessions(user_id,token) values(:i,:t)", i=u["id"], t=digest(token)
    )
    set_session_cookie(response, token)
    await audit("login", u["id"])
    return dict(user=public(u))


@router.post("/sign-in/email")
async def signin(p: Credentials, request: Request, response: Response):
    await limit(
        "login:" + (request.client.host if request.client else "local"), 60, 300
    )
    u = await one("select * from users where email=:e", e=p.email.lower())
    if (
        not u
        or not u["password"]
        or not await asyncio.to_thread(passwords.verify, p.password, u["password"])
    ):
        await audit("login-failed")
        raise HTTPException(401, "Invalid login")
    return await login(u, p.factor, response)


@router.get("/google-code")
async def google_client():
    return {"clientId": os.getenv("GOOGLE_CLIENT_ID", "")}


@router.post("/google-code")
async def exchange(body: dict):
    from authlib.integrations.httpx_client import AsyncOAuth2Client

    if not body.get("code"):
        raise HTTPException(400, "Missing authorization code")
    async with AsyncOAuth2Client(  # pyright: ignore[reportGeneralTypeIssues]
        os.environ["GOOGLE_CLIENT_ID"],
        os.environ["GOOGLE_CLIENT_SECRET"],
        token_endpoint_auth_method="client_secret_post",
    ) as client:
        tokens = await client.fetch_token(
            "https://oauth2.googleapis.com/token",
            code=body["code"],
            redirect_uri="postmessage",
            grant_type="authorization_code",
        )
    return dict(idToken=tokens["id_token"], accessToken=tokens["access_token"])


@router.post("/sign-in/social")
async def social(body: dict, response: Response, request: Request):
    from google.auth.transport.requests import Request as GoogleRequest
    from google.oauth2.id_token import verify_oauth2_token

    await limit(
        "google:" + (request.client.host if request.client else "local"), 30, 300
    )
    try:
        claims = await asyncio.to_thread(
            verify_oauth2_token,
            body["idToken"]["token"],
            GoogleRequest(),
            os.environ["GOOGLE_CLIENT_ID"],
        )
        if claims.get("email_verified") is not True:
            raise ValueError()
    except (KeyError, ValueError, TypeError):
        raise HTTPException(401, "Google verification failed") from None
    e = claims["email"].lower()
    sub = claims["sub"]
    u = await one("select * from users where google_id=:s", s=sub)
    if not u:
        u = await one(
            "insert into users(email,name,google_id,role) values(:e,:n,:s,:r) on conflict do nothing returning *",
            e=e,
            n=claims.get("name", e),
            s=sub,
            r=role(e),
        )
        if not u:
            u = await one(
                "select * from users where email=:e and google_id is null", e=e
            )
            if not u or not body.get("password"):
                return dict(link=True)
            if not u["password"] or not await asyncio.to_thread(
                passwords.verify, body["password"], u["password"]
            ):
                raise HTTPException(401, "Invalid password")
            result = await login(u, body.get("factor"), response)
            if "user" in result:
                await query(
                    "update users set google_id=:s where id=:i and google_id is null",
                    s=sub,
                    i=u["id"],
                )
            return result
    return await login(u, body.get("factor"), response)
