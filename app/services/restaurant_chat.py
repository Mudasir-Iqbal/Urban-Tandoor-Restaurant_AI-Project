"""Gemini-powered waiter orchestration grounded in the live MongoDB menu."""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any

from google import genai
from pymongo.collection import Collection

CONFIRM_RE = re.compile(
    r"\\b(final(?:ize|ise)?|confirm(?:ed)?|place(?:\\s+the)?\\s+order|order\\s+it|"
    r"proceed|yes\\s+place|haan\\s+order|kar\\s+do|final\\s+karo|"
    r"yes|yeah|yup|haan|okay|ok|theek\\s+hai)\\b",
    re.IGNORECASE,
)


def normalize_cart(raw_cart: Any, menu_by_id: dict[str, dict]) -> list[dict]:
    """Keep only available menu items and safe integer quantities."""
    if not isinstance(raw_cart, list):
        return []
    result: list[dict] = []
    for row in raw_cart:
        if not isinstance(row, dict):
            continue
        item_id = str(row.get("item_id", "")).strip()
        item = menu_by_id.get(item_id)
        if not item or not item.get("is_available", False):
            continue
        try:
            quantity = int(row.get("quantity", 1))
        except (TypeError, ValueError):
            continue
        if 1 <= quantity <= 20:
            result.append({"item_id": item_id, "quantity": quantity})
    return result


def cart_details(cart: list[dict], menu_by_id: dict[str, dict]) -> tuple[list[dict], float]:
    lines = []
    total = 0.0
    for row in cart:
        item = menu_by_id[row["item_id"]]
        price = float(item["price_pkr"])
        line_total = price * row["quantity"]
        total += line_total
        lines.append({
            "item_id": item["item_id"],
            "name": item["name"],
            "quantity": row["quantity"],
            "unit_price_pkr": price,
            "line_total_pkr": line_total,
        })
    return lines, total


def run_waiter_turn(
    *, message: str, history: list[dict], cart: list[dict], menu_collection: Collection,
    orders_collection: Collection, api_key: str, model: str, customer_name: str,
    branch_id: str, channel: str,
) -> dict:
    if not api_key:
        raise ValueError("Gemini is not configured on the backend. Set GOOGLE_API_KEY in Render.")
    menu_filter: dict[str, Any] = {"is_available": True}
    if branch_id:
        menu_filter["$or"] = [
            {"branch_ids": branch_id},
            {"branch_ids": {"$exists": False}},
            {"branch_ids": []},
        ]
    menu = list(menu_collection.find(menu_filter, {"_id": 0}).limit(300))
    if not menu:
        return {"reply": "I can't access any available dishes right now. Please ask the restaurant team to update the menu.",
                "cart": [], "cart_lines": [], "total_pkr": 0, "order": None}
    menu_by_id = {str(item["item_id"]): item for item in menu if item.get("item_id")}
    safe_cart = normalize_cart(cart, menu_by_id)
    menu_context = [{
        "item_id": item["item_id"], "name": item["name"], "description": item.get("description", ""),
        "category": item.get("category", ""), "price_pkr": item["price_pkr"],
        "tags": item.get("tags", []), "allergens": item.get("allergens", []),
        "branch_ids": item.get("branch_ids", []),
    } for item in menu]
    history_context = [
        {"role": str(row.get("role", "")), "content": str(row.get("content", ""))[:2000]}
        for row in history[-12:] if isinstance(row, dict) and row.get("role") in {"user", "assistant"}
    ]
    prompt = f"""
You are the friendly, attentive human-style waiter for Urban Tandoor. Speak naturally in the
customer's language (English or Roman Urdu). Be warm, concise and helpful, never robotic.

Use ONLY the LIVE AVAILABLE MENU JSON. Never invent a dish, price, ingredient, availability,
discount, combo or policy. Do not claim a dish is available unless it is in this menu.
Recommend useful complements based on the actual menu: for biryani, consider available raita
and drinks such as chass if present. Suggest one or two relevant add-ons, explain briefly, and
ask whether the customer wants them. After the main meal/add-ons are settled, ask whether they
would like an available dessert or want to finalize. Do not pressure them.

ORDER RULES:
- The current cart is authoritative starting state.
- Return the complete updated cart as item_id + quantity pairs.
- Add a recommended item ONLY after the customer clearly accepts it. A recommendation alone
  must never add it to the cart.
- If the customer asks to remove/change quantity, update the cart accordingly.
- Ask clarifying questions if the dish/quantity is unclear.
- intent must be one of: chat, checkout, place_order.
- Use checkout when the customer is reviewing/finalizing but has not explicitly confirmed.
- Use place_order ONLY when the latest customer message clearly confirms placing the order
  (examples: "final karo", "confirm", "place order", "haan order kar do").
- Never place an order based on an ambiguous "okay" unless the prior assistant explicitly asked
  for final confirmation.
- Do not invent customer, branch, table, delivery address or payment details.
- Output ONLY valid JSON: {{"reply":"...","intent":"chat|checkout|place_order",
  "cart":[{{"item_id":"...","quantity":1}}]}}.

LIVE AVAILABLE MENU:
{json.dumps(menu_context, ensure_ascii=False)}

CURRENT CART:
{json.dumps(safe_cart, ensure_ascii=False)}

RECENT CONVERSATION:
{json.dumps(history_context, ensure_ascii=False)}

CUSTOMER MESSAGE:
{message}
"""
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config={"response_mime_type": "application/json"},
    )
    try:
        payload = json.loads(response.text or "{}")
    except (json.JSONDecodeError, TypeError) as exc:
        raise RuntimeError("The AI waiter returned an unreadable response. Please try again.") from exc

    updated_cart = normalize_cart(payload.get("cart"), menu_by_id)
    intent = payload.get("intent", "chat")
    if intent not in {"chat", "checkout", "place_order"}:
        intent = "chat"
    reply = str(payload.get("reply") or "I can help you choose from our available menu.")

    last_assistant = next(
        (str(row.get("content", "")) for row in reversed(history)
         if isinstance(row, dict) and row.get("role") == "assistant"),
        "",
    )
    confirmation_context = bool(
        re.search(r"place this order|confirm.*order|final karo|place.*order",
                  last_assistant, re.IGNORECASE)
    )
    affirmative = bool(
        re.search(r"\\b(yes|yeah|yup|haan|okay|ok|theek hai)\\b", message, re.IGNORECASE)
    )
    confirmed = bool(CONFIRM_RE.search(message)) or (confirmation_context and affirmative)
    if intent == "place_order" and not confirmed:
        intent = "checkout"

    lines, total = cart_details(updated_cart, menu_by_id)
    if intent == "checkout":
        if not lines:
            reply = "Your cart is empty. Tell me which dish you'd like to order and I'll help you."
            intent = "chat"
        else:
            summary = "\n".join(
                f"- {line['quantity']} × {line['name']} = PKR {line['line_total_pkr']:,.0f}"
                for line in lines
            )
            reply = (
                f"{reply}\n\n**Your order summary**\n{summary}\n"
                f"**Total: PKR {total:,.0f}**\n\n"
                "Would you like me to place this order? Reply **“final karo”** to confirm."
            )

    order = None
    if intent == "place_order":
        if not lines:
            reply = "Your cart is empty, so I can't place an order yet."
            intent = "chat"
        else:
            order_id = f"UT-{uuid.uuid4().hex[:10].upper()}"
            document = {
                "order_id": order_id,
                "customer": customer_name.strip() or "Walk-in customer",
                "branch_id": branch_id,
                "channel": channel,
                "items": lines,
                "total_pkr": total,
                "status": "New",
                "created_at": datetime.now(timezone.utc),
                "source": "ai_waiter",
            }
            orders_collection.insert_one(document)
            order = {key: value for key, value in document.items() if key != "_id"}
            reply = (
                f"Your order is confirmed! **{order_id}**\n\n"
                + "\n".join(f"- {line['quantity']} × {line['name']}" for line in lines)
                + f"\n\n**Total: PKR {total:,.0f}**. Thank you for choosing Urban Tandoor!"
            )
            updated_cart = []
            lines = []
            total = 0.0

    return {
        "reply": reply, "intent": intent, "cart": updated_cart,
        "cart_lines": lines, "total_pkr": total, "order": order,
    }
