# eTail West — StyleFlow Retail Inbound Voice Agent

Inbound AI voice agent for StyleFlow Retail demo at eTail West. Ava handles order tracking, returns, exchanges with 2FA, and smart call transfers to named booth reps.

## Architecture

```
Inbound Call → Aircall → voice_agent.py (Ava / Claude)
                              ↓              ↓              ↓
                       Shopify API      SMS via Aircall   Transfer to rep
                    (orders, GraphQL)   (tracking, 2FA,   (Hima, Lia, Madelyn,
                                         store info)       Elizabeth, Kaitlyn, Megan)
```

## Files

| File | Purpose |
|------|---------|
| `voice_agent.py` | Main Flask agent — all call flow logic |
| `shopify_client.py` | Shopify REST + GraphQL order lookups |
| `sms_client.py` | Aircall SMS sending + 2FA PIN generation |
| `agent_config.json` | Full Aircall agent configuration payload |

## Setup

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Fill in credentials
python voice_agent.py
```

## Call Flows

### Order Tracking
1. Caller provides order number (or email + ZIP fallback)
2. Agent looks up Shopify order → reports status + estimated delivery
3. Offers to SMS tracking link to caller's mobile

### Returns
- Explains Sweat Test Guarantee (30 days, even worn items)
- Distinguishes online vs in-store returns
- Offers to SMS store address and hours

### Exchange (2FA)
1. Confirm order identity
2. Generate 6-digit PIN → send via Aircall SMS
3. Caller reads back PIN → validated
4. Collect item / size / color
5. Route:
   - **Red T-Shirt** (any size) → out of stock → escalate
   - **Jackets** → transfer to fit specialist
   - **Other** → confirm exchange + offer pickup or delivery

### Booth Rep Transfers
Ask to speak with any of: Hima, Lia, Madelyn, Elizabeth, Kaitlyn, Megan

## Shopify Admin Token
- Aircall Dashboard → Integrations → Shopify OR
- Shopify Admin → Apps → Develop apps → Create an app → Admin API access token
- Scopes needed: `read_orders`
