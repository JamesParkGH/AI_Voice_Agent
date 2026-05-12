"""
Python API Action - Triggers Zapier Webhook on New Order

This script simulates a new delivery order being placed and sends
the order data to a Zapier Webhook, which then connects to the MCP server.

Usage:
    python trigger_zapier.py
"""

import os
import requests
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
ZAPIER_WEBHOOK_URL = os.getenv("ZAPIER_WEBHOOK_URL")


def send_new_order(order_data: dict) -> dict:
    """Send a new delivery order to the Zapier webhook.

    Args:
        order_data: Dictionary containing order details.

    Returns:
        Response from Zapier webhook.
    """
    payload = {
        "event": "new_order",
        "timestamp": datetime.now().isoformat(),
        "order": order_data,
    }

    print(f"Sending order to Zapier webhook...")
    print(f"Payload: {json.dumps(payload, indent=2)}")

    try:
        response = requests.post(
            ZAPIER_WEBHOOK_URL,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30,
        )
        response.raise_for_status()
        print(f"Zapier responded with status: {response.status_code}")
        return {"success": True, "status_code": response.status_code, "response": response.text}
    except requests.exceptions.RequestException as e:
        print(f"Error sending to Zapier: {e}")
        return {"success": False, "error": str(e)}


# ============================================================
# Example: Simulate a new order being placed
# ============================================================
if __name__ == "__main__":
    # This simulates the data that would come from your order system
    new_order = {
        "customer_name": "Alice Johnson",
        "pickup_address": "123 Warehouse Blvd, Los Angeles, CA 90001",
        "delivery_address": "456 Elm Street, Pasadena, CA 91101",
        "package_description": "Electronics - 2x monitors",
        "priority": "express",
    }

    print("=" * 50)
    print("  New Delivery Order Received!")
    print("=" * 50)
    print(f"  Customer: {new_order['customer_name']}")
    print(f"  From:     {new_order['pickup_address']}")
    print(f"  To:       {new_order['delivery_address']}")
    print(f"  Package:  {new_order['package_description']}")
    print(f"  Priority: {new_order['priority']}")
    print("=" * 50)
    print()

    result = send_new_order(new_order)

    if result["success"]:
        print("\nOrder successfully sent to Zapier!")
        print("Zapier will now process this and forward to the MCP server.")
    else:
        print(f"\nFailed to send order: {result['error']}")
        print("Make sure you've replaced ZAPIER_WEBHOOK_URL with your actual webhook URL.")
