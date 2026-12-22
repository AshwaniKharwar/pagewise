"""Compare unauthenticated requests through two local Next.js servers."""

import statistics
import time

import httpx


def main():
    for method, path, status in [
        ("GET", "/api/auth/get-session", 200),
        ("GET", "/api/bots", 401),
        ("POST", "/api/auth/sign-in/email", 400),
    ]:
        for port in (3141, 3000):
            url = f"http://localhost:{port}"
            with httpx.Client(
                base_url=url, headers={"Origin": url}, trust_env=False, timeout=90
            ) as client:
                elapsed = []
                for _ in range(51):
                    start = time.perf_counter()
                    response = client.request(
                        method, path, json={} if method == "POST" else None
                    )
                    elapsed.append((time.perf_counter() - start) * 1000)
                    assert response.status_code == status, (
                        path,
                        port,
                        response.status_code,
                    )
                p95 = statistics.quantiles(elapsed[1:], n=100, method="inclusive")[94]
                print(
                    path,
                    port,
                    "first ms",
                    round(elapsed[0], 2),
                    "warm p95 ms",
                    round(p95, 2),
                    flush=True,
                )


if __name__ == "__main__":
    main()
