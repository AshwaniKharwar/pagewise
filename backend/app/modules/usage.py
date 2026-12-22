"""Provider telemetry. Prices are supplied per million tokens, in USD."""

import json
import logging
import os
import time

from app.db import query


async def record(bot, operation, model, started, metadata=None, **extra):
    try:
        counts = metadata.model_dump(mode="json") if metadata else {}
        incoming = counts.get("prompt_token_count") or counts.get("prompt_tokens") or 0
        total = (
            counts.get("total_token_count") or counts.get("total_tokens") or incoming
        )
        prices = json.loads(os.getenv("AI_PRICES_USD", "{}")).get(model)
        cost = (
            (incoming * prices["input"] + (total - incoming) * prices["output"]) / 1e6
            if prices and total
            else None
        )
        await query(
            """insert into usage_events(bot_id,operation,model,metrics)
        select id,:op,:m,:d || jsonb_build_object('owner',user_id) from bots where id=:i""",
            i=bot,
            op=operation,
            m=model,
            d=dict(
                inputTokens=incoming,
                outputTokens=total - incoming,
                estimatedUSD=cost,
                latencyMs=round((time.monotonic() - started) * 1000),
                **extra,
            ),
        )
    except Exception:
        logging.getLogger(__name__).warning("Could not record provider metrics")
