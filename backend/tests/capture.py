"""Probe an isolated local legacy server without credentials or real input."""

import json
import pathlib
import re
import sys
import time

import httpx

root = pathlib.Path(sys.argv[1])
out = {}
with httpx.Client(
    base_url="http://localhost:3141", timeout=90, trust_env=False
) as client:
    for f in sorted((root / "app/api").rglob("route.ts")):
        route = "/" + str(f.parent.relative_to(root / "app"))
        probes = [
            (m, re.sub(r"\[\w+\]", "00000000-0000-0000-0000-000000000001", route))
            for m in re.findall(r"export (?:async )?function (\w+)\(", f.read_text())
        ]
        if "...auth" in route:
            probes = [
                ("GET", "/api/auth/get-session"),
                ("POST", "/api/auth/sign-in/email"),
            ]
        for method, path in probes:
            for _i in range(2):
                start = time.monotonic()
                r = client.request(
                    method,
                    path,
                    json={} if method in ("POST", "PUT", "PATCH") else None,
                )
            try:
                body = r.json()
                shape = sorted(body) if isinstance(body, dict) else type(body).__name__
            except ValueError:
                shape = "text"
            out[method + " " + route] = dict(
                status=r.status_code,
                shape=shape,
                ms=round((time.monotonic() - start) * 1000, 2),
            )
            pathlib.Path("tests/baseline.json").write_text(
                json.dumps(out, indent=2) + "\n"
            )
