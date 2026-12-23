import secrets

import pyotp

from app.db import query
from app.modules import auth


async def register(client, monkeypatch, admin=False):
    address = secrets.token_hex(8) + "@example.com"
    if admin:
        monkeypatch.setenv("ADMIN_EMAIL", address)
    p = dict(email=address, password="Example-password", name="Test")
    sent = []

    async def fake(to, subject, body):
        sent.append(body.split()[3].strip("."))

    monkeypatch.setattr(auth, "mail", fake)
    assert (await client.post("/api/auth/otp/signup/request", json=p)).is_success
    assert (
        await client.post("/api/auth/otp/signup/verify", json={**p, "otp": "x"})
    ).status_code == 400
    assert (
        await client.post("/api/auth/otp/signup/verify", json={**p, "otp": sent[-1]})
    ).is_success
    return p, sent


async def test_identity(client, monkeypatch):
    assert (await client.get("/api/bots")).status_code == 401
    assert (await client.get("/api/auth/get-session")).json() is None
    for _i in range(2):
        p, sent = await register(client, monkeypatch)
        r = await client.post("/api/auth/sign-in/email", json=p)
        uid = r.json()["user"]["id"]
        assert (await client.get("/api/bots")).json() == []
        await query(
            "insert into bots(user_id,bot_name,settings,widget_key) values(:i,:s,'{}',:s)",
            i=uid,
            s=uid,
        )
        assert len((await client.get("/api/bots")).json()) == 1
        assert (
            await client.post(
                "/api/auth/sign-out", headers={"Origin": "https://other.example"}
            )
        ).status_code == 403
        await client.post("/api/auth/sign-out")
    await query("delete from counters where key=:k", k="wait:" + p["email"])
    await client.post("/api/auth/sign-in/email", json=p)
    await client.post("/api/auth/email-otp/request-password-reset", json=p)
    assert (
        await client.post(
            "/api/auth/email-otp/reset-password", json={**p, "otp": sent[-1]}
        )
    ).is_success
    assert (await client.get("/api/auth/get-session")).json() is None


async def test_mfa(client, monkeypatch):
    p, _ = await register(client, monkeypatch, True)
    path = "/api/auth/sign-in/email"
    secret = (await client.post(path, json=p)).json()["setup"]
    r = await client.post(path, json={**p, "factor": pyotp.TOTP(secret).now()})
    p["factor"] = r.headers["X-Recovery-Codes"].split(",")[0]
    assert (await client.post(path, json=p)).is_success
    assert (await client.post(path, json=p)).status_code == 401


async def test_linking(client, monkeypatch):
    from authlib.integrations.httpx_client import AsyncOAuth2Client
    from google.oauth2 import id_token

    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test")

    async def exchange(*args, **kw):
        return {"id_token": "identity", "access_token": "access"}

    monkeypatch.setattr(AsyncOAuth2Client, "fetch_token", exchange)
    tokens = await client.post("/api/auth/google-code", json={"code": "fake"})
    assert tokens.json()["idToken"] == "identity"
    p, _ = await register(client, monkeypatch)
    claims = dict(sub=secrets.token_hex(8), email=p["email"], email_verified=True)
    monkeypatch.setattr(id_token, "verify_oauth2_token", lambda *a: claims)
    url = "/api/auth/sign-in/social"
    body = dict(idToken=dict(token="identity"))
    assert (await client.post(url, json=body)).json()["link"]
    assert (
        await client.post(url, json=dict(**body, password="wrong"))
    ).status_code == 401
    assert (
        await client.post(url, json=dict(**body, password=p["password"]))
    ).is_success
    assert (await client.post(url, json=body)).json()["user"]["email"] == p["email"]
    claims["email_verified"] = False
    assert (await client.post(url, json=body)).status_code == 401


async def test_otp_limits(client, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LOCAL_MAIL", "1")
    monkeypatch.delenv("SMTP_HOST", raising=False)
    address = secrets.token_hex(8) + "@example.com"
    p = dict(email=address, password="Example-password", name="Test")
    path = "/api/auth/otp/signup/"
    assert (await client.post(path + "request", json=p)).is_success
    assert (await client.post(path + "resend", json=p)).status_code == 429
    await query("delete from counters where key=:k", k="wait:" + address)
    assert (await client.post(path + "resend", json=p)).is_success
    assert len(list((tmp_path / ".storage/mail").iterdir())) == 2
    for _ in range(6):
        assert (
            await client.post(path + "verify", json=dict(**p, otp="wrong"))
        ).status_code == 400
    assert (await client.post("/api/auth/sign-in/email", json=p)).status_code == 401
    monkeypatch.setenv("SMTP_HOST", "example.com")
    monkeypatch.setenv("SMTP_FROM", "Bot Web AI Support <support@example.com>")

    async def deliver(message, **kwargs):
        assert kwargs["start_tls"]
        assert str(message["From"]) == "Pagewise Support <support@example.com>"

    monkeypatch.setattr(auth.aiosmtplib, "send", deliver)
    await auth.mail(address, "Example", "Example")


async def test_expired_and_suspended(client, owner):
    await query(
        "update sessions set seen=now()-interval '8 days' where user_id=:i",
        i=owner["id"],
    )
    assert (await client.get("/api/bots")).status_code == 401
    await query("update sessions set seen=now() where user_id=:i", i=owner["id"])
    await query("update users set suspended=true where id=:i", i=owner["id"])
    assert (await client.get("/api/bots")).status_code == 401


async def test_shared_rate_limit():
    import asyncio
    import sys

    import pytest
    from fastapi import HTTPException

    key = "shared:" + secrets.token_hex(12)
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-c",
        "import asyncio,sys; from app.modules.auth import limit; asyncio.run(limit(sys.argv[1],1))",
        key,
    )
    assert await process.wait() == 0
    with pytest.raises(HTTPException) as error:
        await auth.limit(key, 1)
    assert error.value.status_code == 429


async def test_reset_replay_and_audit(client, monkeypatch):
    p, sent = await register(client, monkeypatch)
    assert (
        await client.post("/api/auth/otp/signup/verify", json=dict(**p, otp=sent[-1]))
    ).status_code == 400
    login = await client.post("/api/auth/sign-in/email", json=p)
    uid = login.json()["user"]["id"]
    cookie = client.cookies["pagewise_session"]
    await query("delete from counters where key=:k", k="wait:" + p["email"])
    path = "/api/auth/email-otp/"
    assert (await client.post(path + "request-password-reset", json=p)).is_success
    body = dict(**p, otp=sent[-1])
    for expected in (200, 400):
        assert (
            await client.post(path + "reset-password", json=body)
        ).status_code == expected
    assert (await client.get("/api/bots")).status_code == 401
    audit = await query("select * from audit where actor=:u", u=uid)
    assert audit
    for secret in (cookie, p["password"], *sent):
        assert secret not in str([(r["event"], r["target"]) for r in audit])


async def test_legacy_session_cookie_is_upgraded_and_revoked(client, owner):
    token = client.cookies["pagewise_session"]
    client.cookies.clear()
    client.cookies.set("botweb_session", token)

    blocked = await client.post("/api/bots", headers={"Origin": "https://example.com"})
    assert blocked.status_code == 403
    session = await client.get("/api/auth/get-session")
    assert session.json()["user"]["id"] == str(owner["id"])
    assert session.cookies["pagewise_session"] == token
    assert "HttpOnly" in session.headers["set-cookie"]

    client.cookies.clear()
    upgraded = await client.get(
        "/api/auth/get-session", headers={"Cookie": f"pagewise_session={token}"}
    )
    assert upgraded.json() == session.json()
    client.cookies.set("pagewise_session", token)
    client.cookies.set("botweb_session", token)
    logout = await client.post("/api/auth/sign-out")
    assert logout.is_success
    assert {
        value.split("=", 1)[0] for value in logout.headers.get_list("set-cookie")
    } == {
        "pagewise_session",
        "botweb_session",
    }
    client.cookies.clear()
    for cookie in ("pagewise_session", "botweb_session"):
        session = await client.get(
            "/api/auth/get-session", headers={"Cookie": f"{cookie}={token}"}
        )
        assert session.json() is None
