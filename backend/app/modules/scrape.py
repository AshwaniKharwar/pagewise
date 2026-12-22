import asyncio
import ipaddress
import os
import socket
from urllib.parse import urldefrag, urljoin, urlsplit

import httpx
from bs4 import BeautifulSoup
from fastapi import HTTPException


async def fetch(url):
    for _ in range(5):
        p = urlsplit(url)
        if (
            p.scheme not in ("http", "https")
            or not p.hostname
            or p.username
            or p.port not in (None, 80, 443)
        ):
            raise HTTPException(400, "Invalid URL")
        addresses = await asyncio.get_running_loop().getaddrinfo(
            p.hostname, p.port or 443, type=socket.SOCK_STREAM
        )
        if not addresses or any(
            not ipaddress.ip_address(x[4][0]).is_global for x in addresses
        ):
            raise HTTPException(400, "Public websites only")
        ip = str(addresses[0][4][0])
        pin = p._replace(
            netloc=("[" + ip + "]" if ":" in ip else ip)
            + (f":{p.port}" if p.port else "")
        ).geturl()
        async with httpx.AsyncClient(trust_env=False, timeout=10) as client:
            async with client.stream(
                "GET",
                pin,
                headers={"Host": p.netloc},
                extensions={"sni_hostname": p.hostname},
            ) as res:
                if res.is_redirect:
                    url = urljoin(url, res.headers["location"])
                    continue
                res.raise_for_status()
                data = bytearray()
                async for b in res.aiter_bytes():
                    data.extend(b)
                    if len(data) > 4000000:
                        raise HTTPException(400, "Page too large")
                return bytes(data)
    raise HTTPException(400, "Redirect limit")


async def rendered(url):
    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL"))
        try:
            page = await browser.new_page(service_workers="block")

            async def handle(route):
                kind = route.request.resource_type
                if kind not in ("document", "script", "xhr", "fetch"):
                    return await route.abort()
                try:
                    data = await fetch(route.request.url)
                except Exception:
                    return await route.abort()
                await route.fulfill(
                    body=data,
                    content_type={
                        "document": "text/html",
                        "script": "application/javascript",
                    }.get(kind, "application/json"),
                )

            await page.route("**/*", handle)
            await page.route_web_socket("**/*", lambda ws: ws.close())
            await page.goto(url, wait_until="networkidle", timeout=20000)
            return (await page.content()).encode()
        finally:
            await browser.close()


async def page(url, discover=False):
    import trafilatura

    html = await fetch(url)
    soup = BeautifulSoup(html, "lxml")
    if not soup.get_text(strip=True) or (discover and not soup.find("a")):
        try:
            soup = BeautifulSoup(await rendered(url), "lxml")
        except Exception:
            pass
    if not discover:
        return dict(
            url=url,
            title=soup.title.get_text() if soup.title else url,
            content=trafilatura.extract(str(soup)) or soup.get_text(" ", strip=True),
        )
    links = [url] + [urljoin(url, str(a["href"])) for a in soup.select("a[href]")]
    try:
        xml = BeautifulSoup(await fetch(urljoin(url, "/sitemap.xml")), "xml")
        links.extend(tag.text for tag in xml.find_all("loc"))
    except Exception:
        pass
    return list(
        dict.fromkeys(
            urldefrag(x).url
            for x in links
            if urlsplit(x).netloc == urlsplit(url).netloc
            and urlsplit(x).scheme in ("http", "https")
        )
    )[:50]
