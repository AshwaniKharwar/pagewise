import asyncio
import logging

from app.db import query
from app.modules import rag, storage


async def run():
    while True:
        try:
            for row in await query("select key from objects where deleting limit 10"):
                try:
                    await storage.remove(row["key"])
                except Exception:
                    logging.warning("File cleanup pending")
            if await rag.process():
                continue
        except Exception:
            logging.error("Worker iteration failed")
        await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(run())
