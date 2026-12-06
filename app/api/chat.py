"""Customer-facing AI waiter endpoint."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from pymongo.database import Database

from app.core.config import get_settings
from app.core.database import get_database
from app.services.restaurant_chat import run_waiter_turn

router = APIRouter(tags=["AI Waiter"])


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class CartItem(BaseModel):
    item_id: str = Field(min_length=1, max_length=64)
    quantity: int = Field(ge=1, le=20)


class WaiterTurnRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=12)
    cart: list[CartItem] = Field(default_factory=list, max_length=50)
    customer_name: str = Field(default="", max_length=120)
    branch_id: str = Field(default="", max_length=64)
    channel: Literal["Dine-in", "Pickup", "Delivery"] = "Dine-in"


@router.post("/chat/turn")
def waiter_turn(payload: WaiterTurnRequest, db: Database = Depends(get_database)):
    settings = get_settings()
    if not settings.google_api_key:
        raise HTTPException(status_code=503, detail="AI waiter is not configured. Set GOOGLE_API_KEY on Render.")
    try:
        return run_waiter_turn(
            message=payload.message,
            history=[item.model_dump() for item in payload.history],
            cart=[item.model_dump() for item in payload.cart],
            menu_collection=db["menu_items"],
            orders_collection=db["orders"],
            api_key=settings.google_api_key,
            model=settings.google_chat_model or "gemini-2.5-flash",
            customer_name=payload.customer_name,
            branch_id=payload.branch_id,
            channel=payload.channel,
        )
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI waiter request failed: {type(exc).__name__}") from exc
