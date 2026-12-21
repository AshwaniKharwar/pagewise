from fastapi import APIRouter, Depends

from app.db import query
from app.modules.auth import user

router = APIRouter(prefix="/api/bots")


def view(b):
    return {
        **b["settings"],
        "id": b["id"],
        "userId": b["user_id"],
        "botName": b["bot_name"],
        "widgetApiKey": b["widget_key"],
        "createdAt": b["created_at"],
        "updatedAt": b["updated_at"],
    }


@router.get("")
async def listing(u=Depends(user)):
    return [
        view(b)
        for b in await query(
            "select * from bots where user_id=:u order by created_at desc", u=u["id"]
        )
    ]
