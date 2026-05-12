# HubSpot Deal Lookup — Inbound Voice Agent

Inbound AI voice agent for Beckett Grading Services. Handles order status inquiries by searching HubSpot CRM for deals by invoice number, then delivers the correct verbatim status message based on the deal stage.

## Architecture

```
Inbound Call → Aircall → voice_agent.py (Claude)
                               ↓
                     hubspot_client.py
                     HubSpot CRM API
                     (search deals by invoice number → dealstage)
                               ↓
                     Verbatim status message → Caller
                               ↓
                     Transfer to live agent (when needed)
```

## Files

| File | Purpose |
|------|---------|
| `voice_agent.py` | Main Flask agent — full call flow |
| `hubspot_client.py` | HubSpot deal search + dealstage → message mapping |
| `agent_config.json` | Full Aircall agent configuration payload |

## Setup

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Fill in credentials
python voice_agent.py
```

## HubSpot Token Setup

1. Go to **HubSpot → Settings → Integrations → Private Apps**
2. Create a new Private App
3. Under **Scopes**, enable: `crm.objects.deals.read`
4. Copy the access token into `.env` as `HUBSPOT_ACCESS_TOKEN`

## Call Flow

### Order Status (Happy Path)
1. Caller asks about their order
2. Agent asks for invoice number (numeric, e.g. `923801`)
3. `get_deal_stage` searches HubSpot: `dealname = invoice_number`
4. Agent delivers the verbatim status message for that dealstage
5. Asks if there's anything else

### No Deal Found
Agent asks when the order was delivered, calculates business days:
- **0–2 days** → normal, allow more time
- **3–5 days** → coming up soon, check back in a day or two
- **5+ days** → escalate to live agent

### General Questions
Answered directly from knowledge base — no HubSpot lookup needed.

## Deal Stage → Status Message Map

| Stage | Meaning |
|-------|---------|
| `qualifiedtobuy` | Arrived at Plano facility, being logged |
| `259569498` | Invoiced, entering verification |
| `32836184` | With grading team |
| `259612590` | Grading complete, QC/Label printing |
| `83897692` | Labeling stage |
| `978826640` | Ready for pickup |
| `presentationscheduled` | Completed / shipped |
| `27734168` | Received and in progress |
| `1338982430` | Ready for pickup (alt flow) |
| `27734169` | Shipped |

## Escalation Triggers
- Caller has no invoice number
- Deal not found after 5+ business days
- Caller wants to file a claim or dispute
- HubSpot API fails twice in a row
