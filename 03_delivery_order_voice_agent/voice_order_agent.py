"""
Delivery Order Voice Agent — handles inbound/outbound calls for order management.

Inbound: Customer calls to place an order, check status, or update delivery.
Outbound: Proactively calls customers when their order status changes.

Integrates with:
- MCP server (Google Sheets backend) for order data
- Zapier for workflow automation
- Aircall for telephony
- Claude for AI conversation handling
"""

import json
import os

import anthropic
import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from requests.auth import HTTPBasicAuth

load_dotenv()

app = Flask(__name__)
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

AIRCALL_API_KEY    = os.getenv("AIRCALL_API_KEY")
AIRCALL_API_SECRET = os.getenv("AIRCALL_API_SECRET")
AIRCALL_WEBHOOK_URL = os.getenv("AIRCALL_WEBHOOK_URL")
MCP_SERVER_URL     = os.getenv("MCP_SERVER_URL", "http://localhost:8000")

ORDER_SYSTEM_PROMPT = """You are a friendly AI voice agent for a delivery company. You help customers:
- Place new delivery orders (collect pickup address, delivery address, package description, priority)
- Check the status of existing orders (ask for order ID)
- Update delivery preferences
- Escalate complaints to a human agent

Order priorities: standard (2-3 days), express (next day), same_day.
Order statuses: pending → picked_up → in_transit → delivered (or cancelled).

Keep responses concise and conversational — this is a voice call.
When you have all details to create an order, respond with JSON:
{"action": "create_order", "data": {"customer_name": "", "pickup_address": "", "delivery_address": "", "package_description": "", "priority": ""}}

When checking status, respond with JSON:
{"action": "get_status", "order_id": ""}
"""


def call_mcp_tool(tool_name: str, params: dict) -> dict:
    """Call a tool on the MCP server."""
    try:
        resp = requests.post(
            f"{MCP_SERVER_URL}/tools/{tool_name}",
            json=params,
            timeout=10,
        )
        return resp.json() if resp.status_code == 200 else {"error": resp.text}
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}


def trigger_outbound_status_call(customer_phone: str, order_id: str, new_status: str) -> dict:
    """Fire an outbound call to notify a customer of their order status update."""
    import uuid
    payload = {
        "contact_phone": customer_phone,
        "idempotency_key": str(uuid.uuid4()),
        "context": {
            "order_id": order_id,
            "new_status": new_status,
            "message": f"Your delivery order {order_id} is now {new_status.replace('_', ' ')}.",
        },
    }
    try:
        resp = requests.post(
            AIRCALL_WEBHOOK_URL,
            json=payload,
            auth=HTTPBasicAuth(AIRCALL_API_KEY, AIRCALL_API_SECRET),
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        return {"success": 200 <= resp.status_code < 300, "status_code": resp.status_code}
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": str(e)}


@app.route("/inbound", methods=["POST"])
def handle_inbound():
    """
    Handle an inbound call turn — called by voice platform for each conversation step.

    Body: {"caller_name": "...", "conversation": [{"role": "user/assistant", "content": "..."}]}
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No payload"}), 400

    caller_name  = data.get("caller_name", "there")
    conversation = data.get("conversation", [
        {"role": "user", "content": f"Customer {caller_name} just called."}
    ])

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=400,
        system=ORDER_SYSTEM_PROMPT,
        messages=conversation,
    )
    agent_text = response.content[0].text

    try:
        action = json.loads(agent_text)
        if action.get("action") == "create_order":
            result = call_mcp_tool("create_order", action["data"])
            order_id = json.loads(result.get("result", "{}")).get("order", {}).get("order_id", "N/A")
            return jsonify({"message": f"Your order has been created. Your order ID is {order_id}. You'll receive updates as your package moves through our system."})
        elif action.get("action") == "get_status":
            result = call_mcp_tool("get_order_status", {"order_id": action["order_id"]})
            status = json.loads(result.get("result", "{}")).get("Status", "unknown")
            return jsonify({"message": f"Your order {action['order_id']} is currently {status.replace('_', ' ')}."})
    except (json.JSONDecodeError, KeyError):
        pass

    return jsonify({"message": agent_text})


@app.route("/notify-status-change", methods=["POST"])
def notify_status_change():
    """
    Trigger an outbound call when an order status changes.

    Body: {"customer_phone": "+1...", "order_id": "abc123", "new_status": "in_transit"}
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No payload"}), 400

    result = trigger_outbound_status_call(
        customer_phone=data["customer_phone"],
        order_id=data["order_id"],
        new_status=data["new_status"],
    )
    return jsonify(result)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"}), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8082))
    print(f"Starting Delivery Order Voice Agent on port {port}")
    app.run(port=port, debug=False)
