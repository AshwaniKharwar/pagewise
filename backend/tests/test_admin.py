from app.db import one, query
from app.modules import auth


async def test_grant(client, owner):
    assert (await client.get("/api/admin/users")).status_code == 403
    await query(
        "update users set role='ADMIN',mfa='enrolled' where id=:i", i=owner["id"]
    )
    target = await one(
        "insert into users(name,email) values('Receiver',gen_random_uuid()::text) returning id"
    )
    path = "/api/admin/users/" + str(target["id"])
    assert (
        await client.patch(path + "/access", json={"role": "ADMIN"})
    ).status_code == 403
    assert (await client.patch(path + "/plan", json={"planId": "PRO"})).json()[
        "planId"
    ] == "PRO"
    assert (await client.get(path)).json()["grants"][0]["plan"] == "PRO"
    assert (await client.patch(path + "/plan", json={"planId": "FREE"})).json()[
        "planId"
    ] == "FREE"
    assert (await client.delete(path)).is_success
    assert (
        await client.delete("/api/admin/users/" + str(owner["id"]))
    ).status_code == 403
    assert await one(
        "select id from audit where event='delete-user' and actor=:i", i=owner["id"]
    )


async def test_contact(client, monkeypatch):
    sent = []

    async def fake(*args):
        sent.append(args)

    monkeypatch.setattr(auth, "mail", fake)
    assert (await client.post("/api/contact", json={})).status_code == 400
    body = dict(
        name="A",
        email="name@example.com",
        subject="Pricing question",
        message="Example",
    )
    assert (
        await client.post(
            "/api/contact", json={**body, "subject": "First line\r\nSecond line"}
        )
    ).status_code == 400
    assert (await client.post("/api/contact", json=body)).is_success
    assert [message[:2] for message in sent] == [
        ("ashwanikumarkharwar83+pagewise@gmail.com", "Pricing question")
    ]


async def test_contact_smtp_unavailable(client, monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_USER", "sender@example.com")
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)
    attempts = []

    async def disconnect(message, **options):
        attempts.append(options["password"])
        raise auth.aiosmtplib.SMTPServerDisconnected("Connection lost")

    monkeypatch.setattr(auth.aiosmtplib, "send", disconnect)
    body = dict(name="A", email="name@example.com", subject="Test", message="Example")
    response = await client.post("/api/contact", json=body)
    assert response.status_code == 503
    assert attempts == []

    monkeypatch.setenv("SMTP_PASSWORD", "test-password")
    response = await client.post("/api/contact", json=body)
    assert response.status_code == 503
    assert response.json() == {
        "error": "Email delivery is unavailable. Please try again later."
    }
    assert attempts == ["test-password"]


async def test_admin_journeys(client, owner, bot):
    await query(
        "update users set role='SUPER_ADMIN',mfa='enrolled' where id=:i", i=owner["id"]
    )
    path = "/api/admin/bots/" + bot["id"]
    assert (await client.get(path)).json()["user"]["id"] == str(owner["id"])
    assert (await client.put(path, json={"name": "Changed"})).json()[
        "name"
    ] == "Changed"
    v = (
        await client.post(
            "/api/chat/visitor/register",
            json=dict(botId=bot["id"], visitorToken="token"),
        )
    ).json()
    await query(
        "insert into conversations(bot_id,visitor_id,session_id,message,response) values(:b,:v,'session','private question','private reply')",
        b=bot["id"],
        v=v["id"],
    )
    assert (await client.get(path + "/conversations")).json()["visitors"][0]["id"] == v[
        "id"
    ]
    assert (await client.get(path + "/conversations/" + v["id"])).json()[
        "conversations"
    ][0]["userMessage"] == "private question"
    audit = await query("select event,target from audit where actor=:i", i=owner["id"])
    assert "view-messages" in str(audit) and "private" not in str(audit)
    other = await one(
        "insert into users(email,name) values(gen_random_uuid()::text,'target') returning id"
    )
    uid = str(other["id"])
    path = "/api/admin/users/" + uid + "/access"
    assert (await client.patch(path, json={"role": "ADMIN"})).is_success
    assert (
        await client.patch(path, json={"role": "USER", "suspended": True})
    ).is_success
    assert (await client.patch(path, json={"role": "SUPER_ADMIN"})).status_code == 403
    assert (await client.get("/api/sentry-example-api")).status_code == 410


async def test_access_visibility_and_history(client, owner):
    await query(
        "update users set role='SUPER_ADMIN',mfa='enrolled' where id=:i", i=owner["id"]
    )
    target = await one(
        "insert into users(email,name) values(gen_random_uuid()::text,'Other') returning id"
    )
    uid = str(target["id"])
    path = "/api/admin/users/" + uid
    assert (
        await client.patch(path + "/plan", json=dict(planId="PRO", reason="Trial"))
    ).is_success
    assert (
        await client.patch(path + "/plan", json=dict(planId="FREE", reason="Completed"))
    ).is_success
    assert (await client.patch(path + "/access", json=dict(role="ADMIN"))).is_success
    profile = (await client.get(path)).json()
    assert profile["canChangeRole"] and profile["grants"][0]["revoked"]
    assert [row["event"] for row in profile["audit"]] == [
        "access-change",
        "grant-FREE",
        "grant-PRO",
    ]
    assert (
        await client.patch(path + "/plan", json=dict(planId="PRO"))
    ).status_code == 403
    await query("update users set role='ADMIN' where id=:i", i=owner["id"])
    assert not (await client.get(path)).json()["canChangeRole"]
    assert (
        await client.patch(path + "/access", json=dict(suspended=True))
    ).status_code == 403
