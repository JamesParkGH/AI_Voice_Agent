"""
Outbound Appointment Reminder Agent — Aircall

Reads a CSV of appointments and fires an outbound call via the Aircall
webhook for each contact. Designed to be run before a batch of appointments
to reach patients/customers with automated AI voice reminders.

Usage:
    python trigger_outbound_calls.py                  # uses appointments.csv
    python trigger_outbound_calls.py my_appointments.csv
"""

import csv
import os
import sys
import time
import uuid

import requests
from dotenv import load_dotenv
from requests.auth import HTTPBasicAuth

load_dotenv()

API_KEY    = os.getenv("AIRCALL_API_KEY", "YOUR_API_KEY")
API_SECRET = os.getenv("AIRCALL_API_SECRET", "YOUR_API_SECRET")
WEBHOOK_URL = os.getenv("AIRCALL_WEBHOOK_URL", "YOUR_WEBHOOK_URL")
CSV_FILE   = "appointments.csv"

DELAY_BETWEEN_CALLS = 1.5


def trigger_call(contact_name: str, number: str, appointment_type: str, appointment_time: str) -> dict:
    """Fire a single outbound call via the Aircall webhook."""
    payload = {
        "contact_phone": number,
        "idempotency_key": str(uuid.uuid4()),
        "context": {
            "contact_name": contact_name,
            "appointment_type": appointment_type,
            "appointment_time": appointment_time,
        },
    }

    response = requests.post(
        WEBHOOK_URL,
        json=payload,
        auth=HTTPBasicAuth(API_KEY, API_SECRET),
        headers={"Content-Type": "application/json"},
        timeout=10,
    )
    return {"status_code": response.status_code, "body": response.text}


def main():
    csv_path = sys.argv[1] if len(sys.argv) > 1 else CSV_FILE
    required_columns = {"contact_name", "number", "appointment_type", "appointment_time"}

    try:
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            missing = required_columns - set(reader.fieldnames or [])
            if missing:
                print(f"❌ CSV is missing columns: {missing}")
                sys.exit(1)
            rows = list(reader)
    except FileNotFoundError:
        print(f"❌ CSV file not found: '{csv_path}'")
        sys.exit(1)

    print(f"📋 Found {len(rows)} appointments in '{csv_path}'. Starting calls...\n")
    success_count = failure_count = 0

    for i, row in enumerate(rows, start=1):
        contact_name     = row["contact_name"].strip()
        number           = row["number"].strip()
        appointment_type = row["appointment_type"].strip()
        appointment_time = row["appointment_time"].strip()

        print(f"[{i}/{len(rows)}] Calling {contact_name} at {number}...")

        try:
            result = trigger_call(contact_name, number, appointment_type, appointment_time)
            if 200 <= result["status_code"] < 300:
                print(f"  ✅ Success ({result['status_code']})")
                success_count += 1
            else:
                print(f"  ⚠️  Failed ({result['status_code']}): {result['body']}")
                failure_count += 1
        except requests.exceptions.RequestException as e:
            print(f"  ❌ Request error: {e}")
            failure_count += 1

        if i < len(rows):
            time.sleep(DELAY_BETWEEN_CALLS)

    print(f"\n{'─' * 40}")
    print(f"Done. ✅ {success_count} succeeded  |  ❌ {failure_count} failed")


if __name__ == "__main__":
    main()
