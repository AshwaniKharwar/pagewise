"""Run against isolated local Next development servers on 3141 and 3142."""

import secrets
import statistics
import subprocess
import time
from pathlib import Path
from uuid import uuid4

import httpx
import psycopg
from pwdlib import PasswordHash


def run(port, email, password, name):
    origin = f"http://localhost:{port}"
    with httpx.Client(
        base_url=origin, headers={"Origin": origin}, trust_env=False, timeout=90
    ) as client:
        start = time.perf_counter()
        login = client.post(
            "/api/auth/sign-in/email", json=dict(email=email, password=password)
        )
        login.raise_for_status()
        assert login.json()["user"]["email"] == email
        print(
            port,
            "first sign-in ms",
            round(1000 * (time.perf_counter() - start), 2),
            flush=True,
        )
        for path in ("/api/auth/get-session", "/api/bots"):
            samples = []
            for _ in range(51):
                start = time.perf_counter()
                r = client.get(path)
                samples.append(1000 * (time.perf_counter() - start))
                r.raise_for_status()
                if path.endswith("bots"):
                    assert [b["botName"] for b in r.json()] == [name]
                else:
                    assert r.json()["user"]["email"] == email
            p95 = statistics.quantiles(samples[1:], n=100, method="inclusive")[94]
            print(
                port,
                path,
                "first ms",
                round(samples[0], 2),
                "warm p95 ms",
                round(p95, 2),
                flush=True,
            )


def main():
    uid = str(uuid4())
    email = uid + "@example.com"
    password = secrets.token_hex(14)
    name = "test-" + secrets.token_hex(8)
    old_hash = subprocess.check_output(
        [
            "node",
            "--input-type=module",
            "-e",
            "import {hashPassword} from 'better-auth/crypto';import {readFileSync} from 'node:fs';console.log(await hashPassword(readFileSync(0,'utf8')))",
        ],
        cwd=Path(__file__).resolve().parents[2] / "frontend",
        input=password,
        text=True,
    ).strip()
    with (
        psycopg.connect("dbname=botweb_legacy host=localhost") as old,
        psycopg.connect("dbname=botweb_test host=/tmp") as new,
    ):
        with old.transaction():
            old.execute(
                'insert into "User"(id,name,email,"emailVerified","updatedAt") values(%s,\'Fixture\',%s,true,now())',
                (uid, email),
            )
            old.execute(
                'insert into "Account"(id,"accountId","providerId","userId",password,"updatedAt") values(%s,%s,\'credential\',%s,%s,now())',
                (uid, uid, uid, old_hash),
            )
            old.execute(
                'insert into "Bot"(id,name,"botName","userId","updatedAt") values(%s,\'Fixture\',%s,%s,now())',
                (uid, name, uid),
            )
        try:
            with new.transaction():
                new.execute(
                    "insert into users(id,name,email,password) values(%s,'Fixture',%s,%s)",
                    (uid, email, PasswordHash.recommended().hash(password)),
                )
                new.execute(
                    """insert into bots(user_id,bot_name,settings,widget_key) values(%s,%s,'{"name":"Fixture"}',%s)""",
                    (uid, name, uid),
                )
            run(3141, email, password, name)
            run(3142, email, password, name)
        finally:
            for conn, table in [(old, '"User"'), (new, "users")]:
                with conn.transaction():
                    conn.execute(
                        f"delete from {table} where id=%s and email=%s", (uid, email)
                    )


if __name__ == "__main__":
    main()
