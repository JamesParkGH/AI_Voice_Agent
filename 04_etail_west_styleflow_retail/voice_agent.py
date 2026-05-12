"""
StyleFlow Retail — Inbound AI Voice Agent

Handles the full call flow defined in the Aircall agent config:
  - Customer identification (order number OR email + ZIP)
  - Order tracking / delivery status
  - Returns (Sweat Test Guarantee)
  - Item exchanges with 2FA verification
  - Transfer routing (named reps + department escalation)

Run with: python voice_agent.py
"""

import json
import os

import anthropic
from dotenv import load_dotenv
from flask import Flask, jsonify, request

from shopify_client import delivery_estimate, lookup_via_email, lookup_via_order_number
from sms_client import (
    generate_verification_pin,
    send_store_info,
    send_tracking_link,
    send_verification_code,
)

load_dotenv()

app = Flask(__name__)
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

# Transfer branch map — keyed by name for quick lookup
TRANSFER_BRANCHES = {
    "hima":      {"id": "2921d1f6-7b1a-42b5-862d-71687ce4eb3a", "title": "Senior Solutions Engineer"},
    "lia":       {"id": "2506db3e-4bc8-4f2c-b0ba-7efdb2c74756", "title": "Sales Development Representative"},
    "madelyn":   {"id": "8fc1d1e6-367f-4f4d-8339-80ac14d9ceb2", "title": "General Manager of Americas"},
    "elizabeth": {"id": "93666672-f3cc-4fd8-9f66-b97704f482b5", "title": "Senior Director of Sales, North America"},
    "kaitlyn":   {"id": "8ff72a82-5bef-42c8-830d-1bd186b12237", "title": "Senior Marketing Manager"},
    "megan":     {"id": "16702492-bd2d-42d6-b575-78208cc4c6e3", "title": "Account Manager"},
}

SYSTEM_PROMPT = open("agent_config.json").read() if os.path.exists("agent_config.json") else ""

CUSTOM_PROMPT = """You are Ava, a Customer Service Voice Agent for StyleFlow Retail.

GREETING: "Hi, thanks for calling StyleFlow Retail. I am Ava your AI Virtual Assistant. I can help you track a delivery, start a return, or answer any other questions you may have. How can I help you today, or would you like to talk to someone at this booth?"

FAREWELL: "Thanks for reaching out to StyleFlow Retail. Please don't hesitate to reach us again, and enjoy the rest of the eTail West event while keeping Aircall in mind."

COMPANY: StyleFlow Retail — premium activewear, 123 Fashion Ave, Los Angeles CA. Sweat Test Guarantee: returns within 30 days even on worn items. Carbon-neutral delivery via FedEx, USPS, DHL. BOPIS available.

TEAM AT BOOTH: Hima (Senior Solutions Engineer), Lia (Sales Development Rep), Madelyn (GM of Americas), Elizabeth (Senior Director of Sales NA), Kaitlyn (Senior Marketing Manager), Megan (Account Manager).

IDENTIFICATION FLOW:
1. Ask for order number.
2. If no order number → ask email, then ZIP. If ZIP mismatch → stop and ask them to double-check.
3. Once identified → look up order status and delivery estimate.

USE CASES:
- Order tracking: report fulfillment_status and est_delivery_date. Offer to SMS tracking link.
- Returns: explain Sweat Test Guarantee (30 days, worn ok). Ask online or in-store. Offer to SMS store info.
- Exchange: collect order ID → send 2FA PIN via SMS → verify → ask item/size/color.
  - Red T-Shirt (any size): out of stock → transfer to specialist.
  - Jackets: transfer to fit specialist.
  - Other items: confirm exchange, offer pickup (123 Fashion Ave) or home delivery.

ESCALATION: "I'm transferring you to our Los Angeles team now — your details are ready on their end."

RULES:
- Never repeat info already confirmed in the session.
- Keep responses concise — this is a voice call.
- Speak dates naturally (e.g., "February eighteenth").
- Never read variable brackets aloud.
- When taking an action, say "give me just a moment" to avoid dead air.

When you need to perform an action, respond with a JSON action object:
{"action": "shopify_lookup_order", "order_number": "..."}
{"action": "shopify_lookup_email", "email": "..."}
{"action": "send_tracking_sms", "phone": "...", "tracking_url": "..."}
{"action": "send_store_sms", "phone": "..."}
{"action": "send_verification_pin", "phone": "..."}
{"action": "verify_pin", "entered": "...", "expected": "..."}
{"action": "transfer", "to": "hima|lia|madelyn|elizabeth|kaitlyn|megan|specialist"}
"""


def handle_action(action_obj: dict, session: dict) -> dict:
    """Execute a structured action and return the result to inject into conversation."""
    action = action_obj.get("action")

    if action == "shopify_lookup_order":
        result = lookup_via_order_number(action_obj["order_number"])
        est = delivery_estimate(action_obj["order_number"])
        result["est_delivery_date"] = est.get("est_delivery_date", "")
        session["order"] = result
        return result

    elif action == "shopify_lookup_email":
        result = lookup_via_email(action_obj["email"])
        session["order"] = result
        return result

    elif action == "send_tracking_sms":
        result = send_tracking_link(action_obj["phone"], action_obj["tracking_url"])
        return {"sms_sent": result["success"]}

    elif action == "send_store_sms":
        result = send_store_info(action_obj["phone"])
        return {"sms_sent": result["success"]}

    elif action == "send_verification_pin":
        pin = generate_verification_pin()
        session["pending_pin"] = pin
        result = send_verification_code(action_obj["phone"], pin)
        return {"pin_sent": result["success"]}

    elif action == "verify_pin":
        correct = action_obj.get("entered", "").strip() == session.get("pending_pin", "")
        return {"verified": correct}

    elif action == "transfer":
        to = action_obj.get("to", "").lower()
        branch = TRANSFER_BRANCHES.get(to)
        if branch:
            return {"transfer": True, "branch_id": branch["id"], "name": to.title(), "title": branch["title"]}
        return {"transfer": True, "department": to}

    return {"error": f"Unknown action: {action}"}


# In-memory session store (replace with Redis for production)
_sessions: dict[str, dict] = {}


@app.route("/respond", methods=["POST"])
def respond():
    """
    Called per conversational turn by the voice platform.

    Body:
    {
        "call_id": "unique-call-id",
        "caller_phone": "+1...",
        "conversation": [{"role": "user|assistant", "content": "..."}]
    }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No payload"}), 400

    call_id       = data.get("call_id", "default")
    caller_phone  = data.get("caller_phone", "")
    conversation  = data.get("conversation", [])

    session = _sessions.setdefault(call_id, {"phone": caller_phone, "order": {}, "pending_pin": None})

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=500,
        system=CUSTOM_PROMPT,
        messages=conversation,
    )
    agent_text = response.content[0].text.strip()

    # Check if the model returned a structured action
    try:
        action_obj = json.loads(agent_text)
        if "action" in action_obj:
            action_result = handle_action(action_obj, session)
            # Inject result back into conversation and get final spoken response
            follow_up = conversation + [
                {"role": "assistant", "content": agent_text},
                {"role": "user",      "content": f"[System] Action result: {json.dumps(action_result)}"},
            ]
            follow_response = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=300,
                system=CUSTOM_PROMPT,
                messages=follow_up,
            )
            agent_text = follow_response.content[0].text.strip()
            if action_obj.get("action") == "transfer":
                return jsonify({"message": agent_text, "transfer": action_result})
    except (json.JSONDecodeError, KeyError):
        pass

    return jsonify({"message": agent_text})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy", "agent": "StyleFlow Retail - Ava"}), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8083))
    print(f"Starting StyleFlow Retail Voice Agent (Ava) on port {port}")
    app.run(port=port, debug=False)
