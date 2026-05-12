# Inbound Customer Service Voice Agent

Handles inbound Aircall calls with a Claude-powered AI agent. When a call comes in, the webhook handler looks up the caller's context and feeds it to the AI agent, which responds dynamically based on the conversation.

## Architecture

```
Incoming Call → Aircall → Webhook Handler (port 8080)
                               ↓
                     Caller Context Lookup (Aircall Contacts API)
                               ↓
                     AI Voice Agent / Claude (port 8081)
                               ↓
                     Transfer to: billing / support / sales / appointments
```

## Files

| File | Purpose |
|------|---------|
| `webhook_handler.py` | Flask server receiving Aircall webhook events |
| `voice_agent.py` | Claude-powered response generator for each conversational turn |
| `.env.example` | Environment variable template |

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Fill in Aircall + Anthropic credentials in .env
```

## Run

Start both services (two terminals):

```bash
# Terminal 1 — webhook handler
python webhook_handler.py

# Terminal 2 — AI voice agent
python voice_agent.py
```

## Aircall Dashboard Setup

1. Go to **Integrations → Webhooks → Add a Webhook**
2. Set URL to: `https://your-server.com/webhook`
3. Select events: `call.created`, `call.answered`, `call.ended`
4. Copy the **Webhook Secret** into your `.env`

## Transfer Routing

The AI agent can trigger a transfer by returning a JSON action:

| Department | Triggers when caller mentions |
|---|---|
| `billing` | Payment, invoice, refund, charge |
| `technical_support` | Bug, broken, not working, setup |
| `sales` | Pricing, upgrade, new account |
| `appointments` | Schedule, reschedule, cancel |

## Extending

- Swap `voice_agent.py` AI calls for **Vapi** or **Retell AI** for real-time TTS/STT
- Add a CRM integration (Salesforce, HubSpot) in `get_caller_context()`
- Log call transcripts to Google Sheets or a database
