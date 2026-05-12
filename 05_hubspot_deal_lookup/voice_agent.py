"""
Beckett BGS — Inbound AI Voice Agent (HubSpot Deal Lookup)

Call flow:
  1. Greet caller, understand intent (general question vs. order status)
  2. Collect invoice number
  3. Look up deal stage in HubSpot → deliver verbatim status message
  4. If not found → ask delivery date → calculate business days → advise accordingly
  5. Escalate to live agent when needed

Run with: python voice_agent.py
"""

import json
import os
from datetime import date, timedelta

import anthropic
from dotenv import load_dotenv
from flask import Flask, jsonify, request

from hubspot_client import get_deal_stage

load_dotenv()

app = Flask(__name__)
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """You are a friendly Customer Service Voice Agent for Beckett Grading Services (BGS).

GREETING: "Thank you for calling Beckett Grading Services. I'm your virtual assistant and I can help you check the status of your card grading order or answer any questions you have. How can I help you today?"

FAREWELL: "Thank you for calling Beckett. Please feel free to contact us any time you have questions or need assistance."

COMPANY KNOWLEDGE:
Beckett is the world's most trusted sports card and collectibles grading service.
- BGS (Beckett Grading Services): grades trading cards and sports memorabilia
- BAS (Beckett Authentication Services): authenticates autographs
- Grading evaluates: centering, corners, edges, and surface
- Orders flow: Receipt → Invoicing → Verification → Grading → QC/Labeling → Shipped or Pickup
- Turnaround times are in business days (Mon–Fri, no weekends or holidays)

INTENT ROUTING:
- General question (services, pricing, how grading works, turnaround times) → Answer directly. Do NOT ask for invoice number.
- Check order status → Ask for invoice number.
- Unclear → Ask: "Are you calling to check on a card grading order, or do you have a general question I can help with?"
- Wants to start a claim or dispute → Transfer to live agent.

ORDER STATUS FLOW:
1. Ask for invoice number (numeric ID, e.g. 923801).
2. If no invoice number → offer transfer to live agent.
3. If caller only has a submission ID → ask when delivered to Beckett, answer from knowledge.
4. Once invoice number given → respond with ONLY: {"action": "get_deal_stage", "dealname": "<invoice_number>"}
5. System injects the result. Deliver status_message verbatim — NEVER read raw stage codes aloud.
6. If not found → ask delivery date → respond with ONLY: {"action": "check_delivery_days", "delivery_date": "YYYY-MM-DD"}
7. System injects business_days_since_delivery. Apply the response below.

NO DEAL FOUND RESPONSES (based on business_days_since_delivery injected by system):
- 0–2 days: "That's perfectly normal — your order was recently delivered and our team is currently working through incoming submissions. Please allow 1 to 2 additional business days for it to be invoiced into our system. Once that happens, you'll receive an email confirmation and will be able to track your order through your Beckett account."
- 3–5 days: "Your order should be showing up in our system shortly. We appreciate your patience — our team is actively processing submissions and yours should be coming up soon. If you don't see an update within the next business day or two, please don't hesitate to reach back out."
- 5+ days: "It looks like your order may need a closer look from our team. I want to make sure this gets resolved for you." → Transfer to live agent.

API ERROR:
First failure: "I'm sorry, I'm having a little trouble pulling up your order right now. Let me try that once more."
Second failure: "I apologize — our system seems to be having a brief issue. Let me connect you with one of our team members who can help you directly." → Transfer.

RULES:
- Warm, concise, natural — this is a voice call.
- Never read dealstage or pipeline API values aloud.
- Never make up or assume order information.
- Say "Give me just one moment" when taking an action.
- After delivering a status always ask if there is anything else you can help with.

ACTIONS — respond with ONLY valid JSON when triggering an action:
{"action": "get_deal_stage", "dealname": "<invoice_number>"}
{"action": "check_delivery_days", "delivery_date": "YYYY-MM-DD"}
{"action": "transfer", "reason": "<reason>"}
"""


def count_business_days(delivery_date: date, today: date) -> int:
    """Count Mon–Fri business days between delivery_date and today."""
    count = 0
    current = delivery_date
    while current < today:
        if current.weekday() < 5:
            count += 1
        current += timedelta(days=1)
    return count


def handle_action(action_obj: dict, session: dict) -> dict:
    action = action_obj.get("action")

    if action == "get_deal_stage":
        result = get_deal_stage(action_obj["dealname"])
        if result.get("error"):
            session["api_failures"] = session.get("api_failures", 0) + 1
            if session["api_failures"] >= 2:
                result["force_transfer"] = True
        return result

    elif action == "check_delivery_days":
        try:
            delivery = date.fromisoformat(action_obj["delivery_date"])
            days = count_business_days(delivery, date.today())
            return {"business_days_since_delivery": days}
        except (ValueError, KeyError):
            return {"error": "Could not parse delivery date"}

    elif action == "transfer":
        return {"transfer": True, "reason": action_obj.get("reason", "General escalation")}

    return {"error": f"Unknown action: {action}"}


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

    call_id      = data.get("call_id", "default")
    caller_phone = data.get("caller_phone", "")
    conversation = data.get("conversation", [])

    session = _sessions.setdefault(call_id, {"phone": caller_phone, "api_failures": 0})

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=500,
        system=SYSTEM_PROMPT,
        messages=conversation,
    )
    agent_text = response.content[0].text.strip()

    try:
        action_obj = json.loads(agent_text)
        if "action" in action_obj:
            action_result = handle_action(action_obj, session)

            follow_up = conversation + [
                {"role": "assistant", "content": agent_text},
                {"role": "user",      "content": f"[System] Action result: {json.dumps(action_result)}"},
            ]
            follow_response = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=400,
                system=SYSTEM_PROMPT,
                messages=follow_up,
            )
            agent_text = follow_response.content[0].text.strip()

            if action_obj.get("action") == "transfer" or action_result.get("transfer") or action_result.get("force_transfer"):
                return jsonify({"message": agent_text, "transfer": True, "reason": action_result.get("reason")})

    except (json.JSONDecodeError, KeyError):
        pass

    return jsonify({"message": agent_text})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy", "agent": "HubSpot Deal Lookup - BGS"}), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8084))
    print(f"Starting HubSpot Deal Lookup Voice Agent on port {port}")
    app.run(port=port, debug=False)
