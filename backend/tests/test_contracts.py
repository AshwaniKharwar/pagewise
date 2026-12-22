import asyncio
import json
import re
from pathlib import Path
from uuid import UUID

from app.main import app


async def test_all_legacy_probes(client):
    spec = app.openapi()["paths"]
    routes = {
        (m.upper(), re.sub(r"\{[^}]+\}", "{}", p))
        for p, methods in spec.items()
        for m in methods
    }
    baseline = json.loads(
        await asyncio.to_thread(Path("tests/baseline.json").read_text)
    )
    assert len(baseline) == 75
    for name, expected in baseline.items():
        method, path = name.split()
        if path.endswith("/ws"):
            continue  # exercised by the two-server handshake
        if "...auth" in path:
            path = "/api/auth/" + (
                "get-session" if method == "GET" else "sign-in/email"
            )
        pattern = re.sub(r"\[\w+\]", "{}", path)
        if method != "OPTIONS":
            assert (method, pattern) in routes
        url = re.sub(r"\[\w+\]", str(UUID(int=1)), path)
        h = {"Access-Control-Request-Method": "GET"} if method == "OPTIONS" else {}
        r = await client.request(
            method,
            url,
            headers=h,
            json={} if method in ["PUT", "POST", "PATCH"] else None,
        )
        # Intentional differences: protect diagnostics and require signed payments.
        changes = {
            "GET /api/sentry-example-api": 403,
            "POST /api/webhooks/razorpay": 400,
        }
        assert r.status_code == changes.get(name, expected["status"]), name
        if name not in changes and r.headers.get("content-type", "").startswith(
            "application/json"
        ):
            payload = r.json()
            shape = (
                sorted(payload) if isinstance(payload, dict) else type(payload).__name__
            )
            assert shape == expected["shape"], name
