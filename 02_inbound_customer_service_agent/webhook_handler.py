"""
Inbound Customer Service Voice Agent — Aircall Webhook Handler

Receives real-time Aircall webhook events for inbound calls and routes them
to the correct AI agent flow based on the caller's number and call state.

Run with: python webhook_handler.py
Aircall Dashboard → Integrations → Webhooks → point to your /webhook endpoint
"""

import hashlib
import hmac
import json
import os

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, request

load_dotenv()

app = Flask(__name__)

AIRCALL_API_KEY    = os.getenv("AIRCALL_API_KEY")
AIRCALL_API_SECRET = os.getenv("AIRCALL_API_SECRET")
AIRCALL_WEBHOOK_SECRET = os.getenv("AIRCALL_WEBHOOK_SECRET", "")
AI_AGENT_ENDPOINT  = os.getenv("AI_AGENT_ENDPOINT", "")


def verify_aircall_signature(payload: bytes, signature: str) -> bool:
    """Validate the X-Aircall-Signature header to reject forged requests."""
    if not AIRCALL_WEBHOOK_SECRET:
        return True  # skip verification if secret not configured
    expected = hmac.new(
        AIRCALL_WEBHOOK_SECRET.encode(),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def get_caller_context(phone_number: str) -> dict:
    """Look up CRM context for an inbound caller via Aircall contacts API."""
    url = f"https://api.aircall.io/v1/contacts/search"
    params = {"phone_number": phone_number}
    try:
        resp = requests.get(
            url,
            auth=(AIRCALL_API_KEY, AIRCALL_API_SECRET),
            params=params,
            timeout=5,
        )
        if resp.status_code == 200:
            contacts = resp.json().get("contacts", [])
            if contacts:
                c = contacts[0]
                return {
                    "name": c.get("first_name", "") + " " + c.get("last_name", ""),
                    "email": c.get("emails", [{}])[0].get("value", ""),
                    "phone": phone_number,
                    "found": True,
                }
    except requests.exceptions.RequestException:
        pass
    return {"name": "Unknown Caller", "phone": phone_number, "found": False}


def notify_ai_agent(event_type: str, call_data: dict, caller_context: dict) -> None:
    """Forward the call event to your AI agent endpoint (e.g. Vapi, Retell, or custom)."""
    if not AI_AGENT_ENDPOINT:
        return
    payload = {
        "event": event_type,
        "call": call_data,
        "caller": caller_context,
    }
    try:
        requests.post(AI_AGENT_ENDPOINT, json=payload, timeout=5)
    except requests.exceptions.RequestException:
        pass


@app.route("/webhook", methods=["POST"])
def aircall_webhook():
    raw_body = request.get_data()
    signature = request.headers.get("X-Aircall-Signature", "")

    if not verify_aircall_signature(raw_body, signature):
        return jsonify({"error": "Invalid signature"}), 401

    event = request.get_json(force=True)
    if not event:
        return jsonify({"error": "Empty payload"}), 400

    event_type = event.get("event")
    call_data  = event.get("data", {})
    call_id    = call_data.get("id")
    direction  = call_data.get("direction")
    raw_digits = call_data.get("raw_digits", "")

    print(f"📞 Event: {event_type} | Call ID: {call_id} | Direction: {direction} | From: {raw_digits}")

    if event_type == "call.created" and direction == "inbound":
        caller_context = get_caller_context(raw_digits)
        print(f"   Caller: {caller_context['name']} ({'known' if caller_context['found'] else 'new'})")
        notify_ai_agent(event_type, call_data, caller_context)

    elif event_type == "call.answered":
        print(f"   Call {call_id} answered — AI agent now active")
        notify_ai_agent(event_type, call_data, {})

    elif event_type == "call.ended":
        duration = call_data.get("duration", 0)
        print(f"   Call {call_id} ended — Duration: {duration}s")
        notify_ai_agent(event_type, call_data, {})

    return jsonify({"status": "ok"}), 200


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"}), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    print(f"Starting Inbound Voice Agent webhook handler on port {port}")
    print(f"Aircall → point webhooks to: http://your-server:{port}/webhook")
    app.run(port=port, debug=False)
