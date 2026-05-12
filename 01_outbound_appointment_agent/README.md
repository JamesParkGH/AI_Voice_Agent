# Outbound Appointment Reminder Agent

Reads a CSV of upcoming appointments and fires outbound AI voice calls via Aircall to remind each contact. The AI agent delivers the reminder, can handle reschedule requests, and logs the outcome back to Aircall.

## Architecture

```
appointments.csv → trigger_outbound_calls.py → Aircall Webhook → AI Voice Agent → Contact
                                                                        ↓
                                                              get_call_history.py (review outcomes)
```

## Files

| File | Purpose |
|------|---------|
| `trigger_outbound_calls.py` | Reads CSV and fires outbound calls via Aircall webhook |
| `get_call_history.py` | Fetch and display recent call outcomes from Aircall |
| `appointments.csv` | Sample appointment list (replace with your data) |
| `.env.example` | Environment variable template |

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Fill in your Aircall API credentials in .env
```

## CSV Format

```csv
contact_name,number,appointment_type,appointment_time
James Carter,+11231231234,Wisdom Tooth Extraction,April 3rd at 9:00 AM
```

## Run

```bash
# Trigger outbound calls for all appointments
python trigger_outbound_calls.py

# Use a custom CSV file
python trigger_outbound_calls.py my_appointments.csv

# Review call outcomes (last 5 calls)
python get_call_history.py

# Review last 20 calls
python get_call_history.py 20
```

## Aircall Dashboard Setup

1. Go to **Aircall Dashboard → Integrations → API Keys** and copy your API ID + Token
2. Set up an **Outbound Call Webhook** under **Integrations → Webhooks**
3. Configure your **AI Agent** in Aircall to handle the outbound call script:
   - Greet the contact by name
   - Confirm the appointment type and time
   - Offer to reschedule if needed
   - Log outcome (confirmed / rescheduled / no answer)

## Environment Variables

| Variable | Description |
|----------|-------------|
| `AIRCALL_API_KEY` | Your Aircall API ID |
| `AIRCALL_API_SECRET` | Your Aircall API Token |
| `AIRCALL_WEBHOOK_URL` | Outbound call webhook URL from Aircall dashboard |
