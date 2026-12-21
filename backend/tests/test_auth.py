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
    for i in range(2):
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
