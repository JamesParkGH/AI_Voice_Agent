# AI Voice Agent Projects

A collection of AI-powered voice agent projects built on **Aircall**, **Claude (Anthropic)**, **MCP**, and **Zapier**. Each project is self-contained with its own setup instructions.

---

## Projects

### 01 — Outbound Appointment Reminder Agent
**`01_outbound_appointment_agent/`**

Reads a CSV of upcoming appointments and fires outbound AI voice calls via Aircall to remind each contact. The AI agent delivers the reminder and handles reschedule requests.

- **Direction:** Outbound
- **Integrations:** Aircall API
- **Key file:** `trigger_outbound_calls.py`

---

### 02 — Inbound Customer Service Agent
**`02_inbound_customer_service_agent/`**

Handles inbound Aircall calls with a Claude-powered AI agent. Looks up caller context, understands the reason for calling, and routes to the correct department (billing, tech support, sales, appointments).

- **Direction:** Inbound
- **Integrations:** Aircall Webhooks, Anthropic Claude
- **Key files:** `webhook_handler.py`, `voice_agent.py`

---

### 03 — Delivery Order Voice Agent
**`03_delivery_order_voice_agent/`**

Full-stack voice agent for delivery order management. Handles inbound calls to place orders and check status, plus outbound calls for proactive delivery updates. Orders are stored in Google Sheets via an MCP server; Zapier handles workflow automation.

- **Direction:** Inbound + Outbound
- **Integrations:** Aircall, Anthropic Claude, MCP, Google Sheets, Zapier
- **Key files:** `voice_order_agent.py`, `mcp_server/server.py`, `web_server.py`

---

---

### 04 — eTail West: StyleFlow Retail Inbound Agent
**`04_etail_west_styleflow_retail/`**

Demo built for eTail West. Ava handles order tracking, returns (Sweat Test Guarantee), exchanges with 2FA SMS verification, and smart transfers to named booth reps. Integrates with Shopify (REST + GraphQL) and Aircall SMS.

- **Direction:** Inbound
- **Integrations:** Aircall, Aircall SMS, Shopify API (orders + GraphQL), Anthropic Claude
- **Key files:** `voice_agent.py`, `shopify_client.py`, `sms_client.py`, `agent_config.json`

---

### 05 — HubSpot Deal Lookup
**`05_hubspot_deal_lookup/`**

Inbound agent for Beckett Grading Services. Looks up card grading orders in HubSpot CRM by invoice number and delivers verbatim status messages based on deal stage. Handles the "not found" flow by calculating business days since delivery and advising accordingly. Escalates to live agents for claims or API failures.

- **Direction:** Inbound
- **Integrations:** Aircall, HubSpot CRM API, Anthropic Claude
- **Key files:** `voice_agent.py`, `hubspot_client.py`, `agent_config.json`

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Telephony | Aircall |
| AI / LLM | Anthropic Claude (`claude-sonnet-4-6`) |
| Tool layer | MCP (Model Context Protocol) |
| Data storage | Google Sheets |
| Workflow automation | Zapier |
| E-commerce | Shopify (REST + GraphQL) |
| Web framework | Flask |

## Quick Start

Each project has its own `README.md` and `requirements.txt`. Start with:

```bash
cd 01_outbound_appointment_agent   # or 02_ / 03_
pip install -r requirements.txt
cp .env.example .env
# Fill in credentials, then run
```

## Environment Variables Summary

| Variable | Used by |
|----------|---------|
| `AIRCALL_API_KEY` | All projects |
| `AIRCALL_API_SECRET` | All projects |
| `AIRCALL_WEBHOOK_URL` | 01, 03 |
| `AIRCALL_WEBHOOK_SECRET` | 02 |
| `ANTHROPIC_API_KEY` | 02, 03, 04, 05 |
| `ZAPIER_WEBHOOK_URL` | 03 |
| `MCP_SERVER_URL` | 03 |
| `SHOPIFY_STORE` | 04 |
| `SHOPIFY_ADMIN_TOKEN` | 04 |
| `AIRCALL_SMS_LINE_ID` | 04 |
| `HUBSPOT_ACCESS_TOKEN` | 05 |
