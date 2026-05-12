"""
Aircall Call History — fetch and display recent calls.

Usage:
    python get_call_history.py
    python get_call_history.py 20   # show last 20 calls
"""

import json
import os
import sys
from datetime import datetime

import requests
from dotenv import load_dotenv

load_dotenv()

API_ID    = os.getenv("AIRCALL_API_KEY", "YOUR_API_KEY")
API_TOKEN = os.getenv("AIRCALL_API_SECRET", "YOUR_API_SECRET")


def get_recent_calls(per_page: int = 5) -> None:
    url = "https://api.aircall.io/v1/calls"
    params = {"order": "desc", "per_page": per_page}

    print(f"Fetching {per_page} most recent calls...\n")

    response = requests.get(url, auth=(API_ID, API_TOKEN), params=params)

    if response.status_code != 200:
        print(f"❌ Error {response.status_code}: {response.text}")
        return

    calls = response.json().get("calls", [])
    print(f"✅ Found {len(calls)} calls:\n")

    for call in calls:
        direction   = call.get("direction", "unknown").upper()
        status      = call.get("status", "unknown")
        duration    = call.get("duration", 0)
        timestamp   = call.get("started_at")
        raw_digits  = call.get("raw_digits", "Unknown")
        user        = call.get("user")
        agent_name  = user.get("name") if user else "Unassigned"

        readable_date = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S") if timestamp else "N/A"

        print(f"[{readable_date}] {direction} | Status: {status} | Duration: {duration}s")
        print(f"   From/To: {raw_digits} | Agent: {agent_name}")
        print("─" * 40)


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    get_recent_calls(per_page=count)
