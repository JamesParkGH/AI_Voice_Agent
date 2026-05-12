"""
Shopify API client for StyleFlow Retail.

Wraps the three Shopify actions defined in the Aircall agent config:
- lookup_via_order_number  (REST Orders API)
- lookup_via_email         (GraphQL)
- delivery_estimate        (GraphQL + custom metafield)
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

SHOPIFY_STORE   = os.getenv("SHOPIFY_STORE")        # e.g. nycbooks.myshopify.com
SHOPIFY_TOKEN   = os.getenv("SHOPIFY_ADMIN_TOKEN")  # Admin API access token
API_VERSION     = "2024-01"

HEADERS = {
    "Content-Type": "application/json",
    "X-Shopify-Access-Token": SHOPIFY_TOKEN or "",
}


def _graphql(query: str) -> dict:
    url = f"https://{SHOPIFY_STORE}/admin/api/{API_VERSION}/graphql.json"
    resp = requests.post(url, json={"query": query}, headers=HEADERS, timeout=10)
    resp.raise_for_status()
    return resp.json()


def lookup_via_order_number(order_number: str) -> dict:
    """Retrieve fulfillment status, ZIP, items, tracking URL, and tags."""
    url = f"https://{SHOPIFY_STORE}/admin/api/{API_VERSION}/orders.json"
    params = {"name": order_number, "status": "any"}
    resp = requests.get(url, headers=HEADERS, params=params, timeout=10)
    resp.raise_for_status()
    orders = resp.json().get("orders", [])
    if not orders:
        return {"error": f"No order found for {order_number}"}
    o = orders[0]
    shipping = o.get("shipping_address") or {}
    fulfillments = o.get("fulfillments", [])
    tracking_url = fulfillments[0].get("tracking_url") if fulfillments else o.get("order_status_url")
    return {
        "order_id": o.get("name"),
        "order_status": o.get("fulfillment_status") or "unfulfilled",
        "order_zip": shipping.get("zip", ""),
        "item_name": o["line_items"][0]["name"] if o.get("line_items") else "",
        "tracking_url": tracking_url or "",
        "tags": o.get("tags", ""),
    }


def lookup_via_email(email: str) -> dict:
    """Look up the most recent order by customer email via GraphQL."""
    query = f"""
    {{
      orders(first: 1, query: "email:'{email}'", sortKey: CREATED_AT, reverse: true) {{
        nodes {{
          id
          name
          displayFulfillmentStatus
          statusPageUrl
          shippingAddress {{ zip phone }}
          lineItems(first: 5) {{ nodes {{ title quantity }} }}
          delivery_estimate: metafield(namespace: "custom", key: "delivery_estimate") {{ value }}
        }}
      }}
    }}
    """
    data = _graphql(query)
    nodes = data.get("data", {}).get("orders", {}).get("nodes", [])
    if not nodes:
        return {"error": f"No order found for email {email}"}
    node = nodes[0]
    shipping = node.get("shippingAddress") or {}
    items = node.get("lineItems", {}).get("nodes", [])
    est = node.get("delivery_estimate") or {}
    return {
        "order_id": node.get("name"),
        "order_zip": shipping.get("zip", ""),
        "fulfillment_status": node.get("displayFulfillmentStatus", ""),
        "item_name": items[0]["title"] if items else "",
        "est_delivery_date": est.get("value", ""),
    }


def delivery_estimate(order_number: str) -> dict:
    """Get fulfillment status and estimated delivery date via GraphQL."""
    query = f"""
    {{
      orders(first: 1, query: "name:{order_number}") {{
        nodes {{
          name
          displayFulfillmentStatus
          lineItems(first: 1) {{ nodes {{ title }} }}
          delivery_estimate: metafield(namespace: "custom", key: "delivery_estimate") {{ value }}
        }}
      }}
    }}
    """
    data = _graphql(query)
    nodes = data.get("data", {}).get("orders", {}).get("nodes", [])
    if not nodes:
        return {"error": f"No order found for {order_number}"}
    node = nodes[0]
    items = node.get("lineItems", {}).get("nodes", [])
    est = node.get("delivery_estimate") or {}
    return {
        "order_id": node.get("name"),
        "fulfillment_status": node.get("displayFulfillmentStatus", ""),
        "item_name": items[0]["title"] if items else "",
        "est_delivery_date": est.get("value", ""),
    }
