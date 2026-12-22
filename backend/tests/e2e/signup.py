"""Run against make dev with LOCAL_MAIL=1 and isolated local data."""

import os
import re
import secrets
from pathlib import Path

from playwright.sync_api import sync_playwright

email = secrets.token_hex(8) + "@example.com"
password = "Test-A3!" + secrets.token_hex(12)
with sync_playwright() as p:
    browser = p.chromium.launch(channel=os.getenv("BROWSER_CHANNEL", "chrome"))
    page = browser.new_page()
    page.route(
        "**/*",
        lambda route: (
            route.continue_()
            if route.request.url.startswith("http://localhost:3000/")
            else route.abort()
        ),
    )
    page.on(
        "response",
        lambda r: (
            print(r.status, r.url.split("?")[0], flush=True)
            if "/api/" in r.url
            else None
        ),
    )
    page.on("pageerror", lambda e: print(str(e)[:120]))
    page.goto("http://localhost:3000/signup", timeout=90000)
    page.wait_for_timeout(1500)
    for field, value in [
        ("name", "Migration Test"),
        ("email", email),
        ("password", password),
        ("confirm-password", password),
    ]:
        page.locator(f'input[name="{field}"]').fill(value)
    page.locator("form button[type=submit]").first.click()
    page.locator("#otp").wait_for(timeout=15000)
    msg = next(f for f in Path(".storage/mail").iterdir() if email in f.read_text())
    page.fill("#otp", re.search(r"code is (\d{6})", msg.read_text())[1])
    msg.unlink()
    page.locator("form button[type=submit]").first.click()
    page.wait_for_url("**/dashboard", timeout=45000)
    page.wait_for_timeout(2500)
    assert (
        page.request.get("http://localhost:3000/api/auth/get-session").json()["user"][
            "email"
        ]
        == email
    )
    assert page.request.get("http://localhost:3000/api/bots").json() == []
    print("Dashboard session verified")
    name = "sample-" + secrets.token_hex(5)
    outcome = page.evaluate(
        """async name=>{
        const post=async (path,data)=>fetch(path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
        const bot=await (await post("/api/bots",{botName:name,name:"Local sample"})).json();
        if(!bot.id)throw Error(JSON.stringify(bot));
        const config=await (await fetch("/api/widget/config/"+name)).json();
        if(config.id!==bot.id)throw Error("config");
        const owner=(await (await fetch("/api/live/owner-token")).json()).bots[0];
        const hello=await new Promise((resolve,reject)=>{
          const ws=new WebSocket("ws://localhost:3000/api/live/ws");
          const timeout=setTimeout(()=>{ws.close();reject(Error("No handshake"))},8000);
          ws.onopen=()=>ws.send(JSON.stringify({type:"hello",role:"owner",botId:bot.id,token:owner.token}));
          ws.onmessage=e=>{clearTimeout(timeout);resolve(JSON.parse(e.data).type);ws.close()};
        });
        const chat=await (await post("/api/chat",{botId:bot.id,message:"Hello",sessionId:crypto.randomUUID()})).text();
        return [hello,chat.includes('"done"')];
    }""",
        name,
    )
    assert outcome == ["hello-ok", True], outcome
    page.reload()
    page.get_by_text("Local sample", exact=True).first.wait_for()
    print("Bot creation, widget config, WebSocket and SSE through Next.js verified")
    browser.close()
