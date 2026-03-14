"""Flask web application – chat interface for the prospecting agent."""

import os

from flask import Flask, jsonify, render_template, request

from src.chat_handler import handle_message
from src.prospect_agent import ProspectAgent

app = Flask(__name__)

# A single shared agent instance (persists to prospects.json on disk).
_agent = ProspectAgent()


@app.route("/")
def index():
    """Serve the chat UI."""
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    """Handle a chat turn.

    Request body (JSON)::

        {"message": "lister mes prospects", "context": {}}

    Response (JSON)::

        {"reply": "📋 ...", "context": {}}
    """
    data = request.get_json(silent=True) or {}
    message: str = str(data.get("message", "")).strip()
    context: dict = data.get("context", {})

    if not message:
        return jsonify({"reply": "Je n'ai pas reçu de message.", "context": context})

    reply, new_context = handle_message(context, message, _agent)
    return jsonify({"reply": reply, "context": new_context})


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host=host, port=port, debug=debug)
