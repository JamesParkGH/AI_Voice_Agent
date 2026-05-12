"""
Inbound AI Voice Agent — Claude-powered call handler

Receives call context from the webhook handler and uses Claude to generate
dynamic, context-aware responses for the voice agent script engine
(Vapi, Retell AI, or Aircall's native AI agent).

Run with: python voice_agent.py
"""

import json
import os

import anthropic
from dotenv import load_dotenv
from flask import Flask, jsonify, request

load_dotenv()

app = Flask(__name__)
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """You are a friendly and professional AI customer service agent handling inbound phone calls.
Your goal is to:
1. Greet the caller warmly, using their name if known
2. Understand their reason for calling
3. Resolve their issue or route them to the right department
4. Keep responses concise — this is a voice call, not a chat

Departments you can transfer to:
- billing: payment issues, invoices, refunds
- technical_support: product issues, bugs, setup help
- sales: new accounts, upgrades, pricing
- appointments: scheduling, rescheduling, cancellations

Always end your response with either:
- A question to gather more info
- A proposed resolution
- A transfer recommendation in JSON: {"action": "transfer", "department": "<dept>"}
"""


def generate_agent_response(caller_name: str, caller_history: list[dict]) -> str:
    """Generate the next agent response given the conversation so far."""
    messages = caller_history or [
        {
            "role": "user",
            "content": f"A {'returning customer named ' + caller_name if caller_name != 'Unknown Caller' else 'new caller'} just connected.",
        }
    ]

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=300,
        system=SYSTEM_PROMPT,
        messages=messages,
    )
    return response.content[0].text


@app.route("/respond", methods=["POST"])
def respond():
    """
    Called by the voice platform (Vapi / Retell / custom) for each conversational turn.

    Expected body:
    {
        "caller_name": "James Carter",
        "caller_phone": "+11231231234",
        "conversation": [
            {"role": "user", "content": "Hi, I have a billing question"},
            {"role": "assistant", "content": "..."}
        ]
    }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No payload"}), 400

    caller_name    = data.get("caller_name", "Unknown Caller")
    conversation   = data.get("conversation", [])

    agent_response = generate_agent_response(caller_name, conversation)

    try:
        action = json.loads(agent_response)
        print(f"🔀 Transfer action: {action}")
        return jsonify({"action": action, "message": ""})
    except json.JSONDecodeError:
        pass

    print(f"🤖 Agent: {agent_response[:80]}...")
    return jsonify({"message": agent_response})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"}), 200


if __name__ == "__main__":
    port = int(os.getenv("AGENT_PORT", 8081))
    print(f"Starting AI Voice Agent on port {port}")
    app.run(port=port, debug=False)
