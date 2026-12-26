import asyncio
import logging
import os

from app.db import query
from app.modules import live, rag, storage
from app.modules.billing import maintain


async def run():
    while True:
        try:
            for row in await query("select key from objects where deleting limit 10"):
                try:
                    await storage.remove(row["key"])
                except Exception:
                    logging.warning("File cleanup pending")
            try:
                await maintain()
            except Exception:
                logging.warning("Billing queue pending")
            if await rag.process():
                continue
        except Exception:
            logging.error("Worker iteration failed")
        await asyncio.sleep(2)


async def main():
    async with asyncio.TaskGroup() as tg:
        if os.getenv("PAGEWISE_WORKER_DEADLINES") == "1":
            tg.create_task(live.deadlines())
        await run()


if __name__ == "__main__":
    asyncio.run(main())
