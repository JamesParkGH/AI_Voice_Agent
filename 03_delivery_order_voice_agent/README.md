# Delivery Order Voice Agent

AI-powered voice agent for delivery order management. Handles both inbound calls (customers placing orders, checking status) and outbound calls (proactive delivery status updates). Orders are stored in Google Sheets via an MCP server; workflow automation runs through Zapier.

## Architecture

```
Inbound Call → Aircall → voice_order_agent.py (Claude) → MCP Server → Google Sheets
                                                               ↕
Outbound Call ← Aircall ← voice_order_agent.py ← Order status change
                                    ↕
                         trigger_zapier.py → Zapier → Slack/Email/Sheets
```

## Files

| File | Purpose |
|------|---------|
| `voice_order_agent.py` | Main AI agent — inbound handler + outbound status notifications |
| `mcp_server/server.py` | MCP server with Google Sheets backend (create, get, update, list orders) |
| `web_server.py` | Flask web UI for placing orders via browser |
| `trigger_zapier.py` | Sends new orders to Zapier for workflow automation |
| `order_ui.html` | Frontend order form |

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Fill in all credentials in .env
```

### Google Sheets Setup

1. Create a Google Cloud project and enable the **Sheets API** and **Drive API**
2. Create a **Service Account** and download `credentials.json`
3. Place `credentials.json` in this project folder
4. Create a Google Sheet named **"Delivery Orders"** and share it with the service account email

## Run

```bash
# Terminal 1 — MCP server (Google Sheets backend)
python mcp_server/server.py

# Terminal 2 — Voice agent + outbound caller
python voice_order_agent.py

# Terminal 3 — Web UI (optional)
python web_server.py
# Open http://localhost:5000
```

## API Endpoints

### Inbound Call Turn
```
POST /inbound
{
  "caller_name": "Alice Johnson",
  "conversation": [
    {"role": "user", "content": "Hi, I need to ship a package to Pasadena"}
  ]
}
```

### Outbound Status Notification
```
POST /notify-status-change
{
  "customer_phone": "+11231231234",
  "order_id": "abc12345",
  "new_status": "in_transit"
}
```

## MCP Tools

| Tool | Description |
|------|-------------|
| `create_order` | Create a new delivery order in Google Sheets |
| `get_order_status` | Look up an order by ID |
| `update_order_status` | Move order through its lifecycle |
| `list_orders` | List all orders, optionally filtered by status |

## Order Lifecycle

```
pending → picked_up → in_transit → delivered
                                 ↘ cancelled
```

## Zapier Integration

1. Create a Zap with **Webhooks → Catch Hook** as the trigger
2. Copy the webhook URL into `.env` as `ZAPIER_WEBHOOK_URL`
3. Add Zapier actions: Slack notification, Google Sheets logging, email alert
4. Run `python trigger_zapier.py` to test the integration
