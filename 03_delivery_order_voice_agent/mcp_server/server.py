"""
MCP Server for Delivery Order Management — backed by Google Sheets

All orders are read from and written to the 'Delivery Orders' Google Sheet,
so Claude Desktop and the order UI share the same live data.

Run with: python mcp_server/server.py
"""

import json
import uuid
from datetime import datetime
from pathlib import Path

import gspread
from google.oauth2.service_account import Credentials
from mcp.server.fastmcp import FastMCP

# ── Google Sheets setup ──────────────────────────────────────────────────────

CREDENTIALS_FILE = Path(__file__).parent.parent / "credentials.json"
SHEET_NAME = "Delivery Orders"
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

HEADERS = ["Timestamp", "Customer Name", "Pickup Address",
           "Delivery Address", "Package", "Priority", "Order ID", "Status"]


def get_sheet() -> gspread.Worksheet:
    creds = Credentials.from_service_account_file(str(CREDENTIALS_FILE), scopes=SCOPES)
    client = gspread.authorize(creds)
    spreadsheet = client.open(SHEET_NAME)
    worksheet = spreadsheet.sheet1

    # Ensure headers include Order ID and Status columns
    existing = worksheet.row_values(1)
    if "Order ID" not in existing:
        worksheet.update_cell(1, 7, "Order ID")
    if "Status" not in existing:
        worksheet.update_cell(1, 8, "Status")

    return worksheet


def rows_as_dicts(worksheet: gspread.Worksheet) -> list[dict]:
    """Return all data rows as a list of dicts, skipping the header."""
    records = worksheet.get_all_records(expected_headers=HEADERS, numericise_ignore=["all"])
    return records


# ── MCP Server ───────────────────────────────────────────────────────────────

mcp = FastMCP("Delivery Order Manager")


@mcp.tool()
def create_order(
    customer_name: str,
    pickup_address: str,
    delivery_address: str,
    package_description: str,
    priority: str = "standard",
) -> str:
    """Create a new delivery order and save it to Google Sheets.

    Args:
        customer_name: Name of the customer placing the order.
        pickup_address: Address to pick up the package.
        delivery_address: Address to deliver the package.
        package_description: Brief description of the package.
        priority: Order priority - 'standard', 'express', or 'same_day'.
    """
    order_id = str(uuid.uuid4())[:8]
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    worksheet = get_sheet()
    worksheet.append_row([
        timestamp,
        customer_name,
        pickup_address,
        delivery_address,
        package_description,
        priority,
        order_id,
        "pending",
    ])

    order = {
        "order_id": order_id,
        "customer_name": customer_name,
        "pickup_address": pickup_address,
        "delivery_address": delivery_address,
        "package_description": package_description,
        "priority": priority,
        "status": "pending",
        "created_at": timestamp,
    }
    return json.dumps({"message": "Order created and saved to Google Sheets", "order": order}, indent=2)


@mcp.tool()
def get_order_status(order_id: str) -> str:
    """Get the current status of a delivery order from Google Sheets.

    Args:
        order_id: The unique ID of the order to look up.
    """
    worksheet = get_sheet()
    records = rows_as_dicts(worksheet)

    for row in records:
        if str(row.get("Order ID", "")).strip() == order_id.strip():
            return json.dumps(row, indent=2)

    return json.dumps({"error": f"Order '{order_id}' not found"})


@mcp.tool()
def update_order_status(order_id: str, new_status: str) -> str:
    """Update the status of a delivery order in Google Sheets.

    Args:
        order_id: The unique ID of the order to update.
        new_status: New status - 'pending', 'picked_up', 'in_transit', 'delivered', or 'cancelled'.
    """
    valid_statuses = ["pending", "picked_up", "in_transit", "delivered", "cancelled"]
    if new_status not in valid_statuses:
        return json.dumps({"error": f"Invalid status. Must be one of: {valid_statuses}"})

    worksheet = get_sheet()
    all_values = worksheet.get_all_values()

    for i, row in enumerate(all_values):
        if i == 0:
            continue  # skip header
        if len(row) >= 7 and str(row[6]).strip() == order_id.strip():
            row_number = i + 1
            worksheet.update_cell(row_number, 8, new_status)
            return json.dumps({
                "message": f"Order '{order_id}' updated to '{new_status}'",
                "order_id": order_id,
                "new_status": new_status,
            }, indent=2)

    return json.dumps({"error": f"Order '{order_id}' not found"})


@mcp.tool()
def list_orders(status_filter: str = "") -> str:
    """List all delivery orders from Google Sheets, optionally filtered by status.

    Args:
        status_filter: Optional status to filter by (e.g., 'pending', 'in_transit').
    """
    worksheet = get_sheet()
    records = rows_as_dicts(worksheet)

    if status_filter:
        records = [r for r in records if str(r.get("Status", "")).lower() == status_filter.lower()]

    if not records:
        msg = f"No orders found" + (f" with status '{status_filter}'" if status_filter else "")
        return json.dumps({"message": msg, "orders": []})

    return json.dumps({"total": len(records), "orders": records}, indent=2)


if __name__ == "__main__":
    print("Starting Delivery Order MCP Server (Google Sheets backend)...")
    mcp.run()
