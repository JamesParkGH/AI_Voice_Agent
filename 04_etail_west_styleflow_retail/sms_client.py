"""
Aircall SMS client for StyleFlow Retail.

Wraps the aircall_send_sms action and the generate_verification_pin action
defined in the Aircall agent config.
"""

import os
import random
import requests
from dotenv import load_dotenv
from requests.auth import HTTPBasicAuth

load_dotenv()

AIRCALL_API_KEY    = os.getenv("AIRCALL_API_KEY")
AIRCALL_API_SECRET = os.getenv("AIRCALL_API_SECRET")
DEFAULT_LINE_ID    = os.getenv("AIRCALL_SMS_LINE_ID", "310583")


def generate_verification_pin() -> str:
    """Generate a random 6-digit PIN for 2FA verification."""
    # Mirrors the randomnumberapi.com call in the agent config
    pin = str(random.randint(100000, 999999))
    return pin


def send_sms(to_phone: str, message_body: str, line_id: str = DEFAULT_LINE_ID) -> dict:
    """Send an SMS via Aircall Numbers API.

    Args:
        to_phone: Recipient phone in E.164 format (e.g. +13101234567).
        message_body: Text content of the message.
        line_id: Aircall number ID (defaults to env var AIRCALL_SMS_LINE_ID).
    """
    url = f"https://api.aircall.io/v1/numbers/{line_id}/messages/send"
    payload = {"to": to_phone, "body": message_body}
    resp = requests.post(
        url,
        json=payload,
        auth=HTTPBasicAuth(AIRCALL_API_KEY, AIRCALL_API_SECRET),
        headers={"Content-Type": "application/json"},
        timeout=10,
    )
    return {
        "success": 200 <= resp.status_code < 300,
        "status_code": resp.status_code,
        "message_id": resp.json().get("id") if resp.ok else None,
        "delivery_status": resp.json().get("status") if resp.ok else resp.text,
    }


def send_tracking_link(to_phone: str, tracking_url: str, line_id: str = DEFAULT_LINE_ID) -> dict:
    message = f"StyleFlow Retail: Track your order here: {tracking_url}"
    return send_sms(to_phone, message, line_id)


def send_store_info(to_phone: str, line_id: str = DEFAULT_LINE_ID) -> dict:
    message = "StyleFlow Retail: 123 Fashion Ave, LA. Open 9AM-9PM daily."
    return send_sms(to_phone, message, line_id)


def send_verification_code(to_phone: str, pin: str, line_id: str = DEFAULT_LINE_ID) -> dict:
    message = f"Your StyleFlow Retail verification code is {pin}"
    return send_sms(to_phone, message, line_id)
