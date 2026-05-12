"""
HubSpot CRM client for Beckett Grading Services.

Implements the get_deal_stage action from the Aircall agent config:
searches deals by invoice number (dealname) and returns the deal stage
and pipeline so the voice agent can relay the correct status message.
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

HUBSPOT_TOKEN = os.getenv("HUBSPOT_ACCESS_TOKEN")

# Maps HubSpot dealstage values → spoken status messages (verbatim from agent config)
STAGE_MESSAGES = {
    "qualifiedtobuy": (
        "Your submission has arrived at our Plano facility and is being logged into the grading queue. "
        "Turnaround time begins one business day after receipt."
    ),
    "259569498": (
        "Your submission has been invoiced and is now entering verification. Our team is reviewing each card "
        "against your submission form before your order moves to grading."
    ),
    "32836184": (
        "Your cards are now with our grading team and will be evaluated against Beckett's trusted standards "
        "for centering, corners, edges, and surface. Grading is prioritized by the service level you selected."
    ),
    "259612590": (
        "Our graders have finished evaluating your submission. Your cards are now moving through Label Printing "
        "and Quality Control, where each label is produced and every slab is inspected before final encapsulation."
    ),
    "83897692": (
        "Your Card Grading order is now in the labeling stage, where each item is being finalized and sealed "
        "for protection. This is one of the final steps before completion, and your order is getting close to "
        "being ready. We'll keep you updated along the way with email order status updates."
    ),
    "978826640": (
        "Your Card Grading order is ready for pick up. Please check your email for your 'Ready for Pick Up' "
        "notification, where you'll find the link to schedule your appointment. Be sure to bring a valid ID "
        "along with your order confirmation when you arrive. We're excited for you to receive your items and "
        "appreciate the trust you've placed in us."
    ),
    "presentationscheduled": (
        "Your Card Grading order has been completed and, based on the delivery method selected, has either been "
        "shipped or prepared for pickup. We appreciate the trust you've placed in us to protect your collection "
        "and thank you for choosing Beckett as part of your collector journey. Once received, please inspect your "
        "package before opening. If you notice any issues, retain all packaging materials and contact our customer "
        "service team within 48 hours."
    ),
    "27734168": (
        "Good news — your Card Grading submission has been received by Beckett and is now in progress. Your items "
        "have entered the process, and our team is getting to work. We'll keep you updated along the way with "
        "email order status updates."
    ),
    "1338982430": (
        "Your Card Grading order is ready for pick up. Please refer to your 'Ready for Pick Up' email to access "
        "the link and schedule your appointment. Be sure to bring a valid ID along with your order confirmation "
        "when you arrive. We'll keep you updated along the way with email order status updates."
    ),
    "27734169": (
        "Your Card Grading order has shipped. Please check your email for your shipping confirmation, where you'll "
        "find your tracking information. If this is a pickup order, please refer to your 'Ready for Pickup' email "
        "to schedule your appointment before arriving. We'll keep you updated along the way with email order "
        "status updates."
    ),
}


def get_deal_stage(dealname: str) -> dict:
    """Search HubSpot for a deal by invoice number and return stage + status message.

    Args:
        dealname: Invoice number provided by the caller (e.g. "923801").

    Returns:
        dict with keys: dealstage, pipeline, status_message, found (bool)
    """
    url = "https://api.hubapi.com/crm/v3/objects/deals/search"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {HUBSPOT_TOKEN}",
    }
    body = {
        "filterGroups": [
            {
                "filters": [
                    {
                        "propertyName": "dealname",
                        "operator": "EQ",
                        "value": str(dealname),
                    }
                ]
            }
        ],
        "properties": ["dealstage", "pipeline"],
    }

    try:
        resp = requests.post(url, json=body, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        results = data.get("results", [])

        if not results:
            return {"found": False, "dealstage": None, "pipeline": None, "status_message": None}

        props = results[0].get("properties", {})
        stage = props.get("dealstage", "")
        pipeline = props.get("pipeline", "")
        message = STAGE_MESSAGES.get(stage, None)

        return {
            "found": True,
            "dealstage": stage,
            "pipeline": pipeline,
            "status_message": message,
        }

    except requests.exceptions.RequestException as e:
        return {"found": False, "error": str(e), "dealstage": None, "pipeline": None}
