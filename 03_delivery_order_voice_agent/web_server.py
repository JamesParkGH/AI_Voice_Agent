"""
Flask web server — serves the order UI and proxies requests to Zapier.
Avoids CORS issues by making the Zapier call from Python (server-side).

Run with: python web_server.py
Then open: http://localhost:5000
"""

import os
import requests
from datetime import datetime
from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_from_directory

load_dotenv()
app = Flask(__name__, static_folder=".")

ZAPIER_WEBHOOK_URL = os.getenv("ZAPIER_WEBHOOK_URL")


@app.route("/")
def index():
    return send_from_directory(".", "order_ui.html")


@app.route("/send-order", methods=["POST"])
def send_order():
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "error": "No data received"}), 400

    payload = {
        "event": "new_order",
        "timestamp": datetime.now().isoformat(),
        "order": data,
    }

    try:
        response = requests.post(ZAPIER_WEBHOOK_URL, json=payload, timeout=30)
        response.raise_for_status()
        return jsonify({"success": True})
    except requests.exceptions.RequestException as e:
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    print("Starting Order UI server at http://localhost:5000")
    app.run(port=5000, debug=False)
