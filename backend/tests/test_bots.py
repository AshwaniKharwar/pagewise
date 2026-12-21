async def test_bots(client, bot):
    path = "/api/bots/" + bot["id"]
    assert (await client.post("/api/bots", json=bot)).status_code == 409
    assert (
        await client.post("/api/bots", json=dict(name="Other", botName="other-bot"))
    ).status_code == 403
    assert (await client.put(path, json=dict(name="Edited"))).json()["name"] == "Edited"
    assert (await client.post(path + "/api-key/regenerate")).json()[
        "widgetApiKey"
    ] != bot["widgetApiKey"]
    assert (await client.delete(path)).is_success
    assert (await client.get(path)).status_code == 404


async def test_files(client, owner):
    url = "/api/avatar/upload?filename=image.png"
    h = {"Content-Type": "image/png"}
    assert (
        await client.post(url, content=b"x" * 2097153, headers=h)
    ).status_code == 400
    link = (await client.post(url, content=b"png", headers=h)).json()
    assert (await client.get(link["url"])).content == b"png"
    await client.request("DELETE", "/api/avatar", json=link)
    assert (await client.get(link["url"])).status_code == 404
