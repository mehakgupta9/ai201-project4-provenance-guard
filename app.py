from flask import Flask, request, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from uuid import uuid4

from detector import analyze_content, generate_transparency_label
from audit_log import write_log, get_log

app = Flask(__name__)
CONTENT_STORE = {}

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[],
    storage_uri="memory://"
)


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Provenance Guard API is running"
    })


@app.route("/submit", methods=["POST"])
@limiter.limit("10 per minute;100 per day")
def submit():
    data = request.get_json()

    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400

    text = data.get("text")
    creator_id = data.get("creator_id")

    if not text:
        return jsonify({"error": "Missing required field: text"}), 400

    if not creator_id:
        return jsonify({"error": "Missing required field: creator_id"}), 400

    content_id = str(uuid4())

    analysis = analyze_content(text)

    final_result = analysis["final"]
    signals = analysis["signals"]

    attribution = final_result["attribution"]
    confidence = final_result["confidence"]
    combined_ai_score = final_result["combined_ai_score"]

    label = generate_transparency_label(attribution, confidence)

    log_entry = {
        "content_id": content_id,
        "creator_id": creator_id,
        "attribution": attribution,
        "confidence": confidence,
        "combined_ai_score": combined_ai_score,
        "llm_score": signals["llm"].get("llm_score", 0.5),
        "llm_attribution": signals["llm"].get("attribution", "uncertain"),
        "stylometric_score": signals["stylometric"].get("stylometric_score", 0.5),
        "stylometric_attribution": signals["stylometric"].get(
            "stylometric_attribution",
            "uncertain"
        ),
        "status": "classified"
    }

    CONTENT_STORE[content_id] = {
        "content_id": content_id,
        "creator_id": creator_id,
        "text": text,
        "attribution": attribution,
        "confidence": confidence,
        "combined_ai_score": combined_ai_score,
        "signals": signals,
        "label": label,
        "status": "classified"
    }

    write_log(log_entry)

    return jsonify({
        "content_id": content_id,
        "creator_id": creator_id,
        "attribution": attribution,
        "confidence": confidence,
        "combined_ai_score": combined_ai_score,
        "label": label,
        "signals": signals,
        "status": "classified"
    })


@app.route("/log", methods=["GET"])
def log():
    return jsonify({
        "entries": get_log()
    })


@app.route("/appeal", methods=["POST"])
def appeal():
    data = request.get_json()

    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400

    content_id = data.get("content_id")
    creator_reasoning = data.get("creator_reasoning")

    if not content_id:
        return jsonify({"error": "Missing required field: content_id"}), 400

    if not creator_reasoning:
        return jsonify({"error": "Missing required field: creator_reasoning"}), 400

    if content_id not in CONTENT_STORE:
        return jsonify({"error": "Content ID not found"}), 404

    CONTENT_STORE[content_id]["status"] = "under_review"

    original_decision = {
        "attribution": CONTENT_STORE[content_id]["attribution"],
        "confidence": CONTENT_STORE[content_id]["confidence"],
        "combined_ai_score": CONTENT_STORE[content_id]["combined_ai_score"],
        "signals": CONTENT_STORE[content_id]["signals"],
        "label": CONTENT_STORE[content_id]["label"]
    }

    log_entry = {
        "event_type": "appeal",
        "content_id": content_id,
        "creator_id": CONTENT_STORE[content_id]["creator_id"],
        "appeal_reasoning": creator_reasoning,
        "original_decision": original_decision,
        "status": "under_review"
    }

    write_log(log_entry)

    return jsonify({
        "message": "Appeal received successfully.",
        "content_id": content_id,
        "status": "under_review",
        "appeal_reasoning": creator_reasoning
    })


if __name__ == "__main__":
    app.run(debug=True)