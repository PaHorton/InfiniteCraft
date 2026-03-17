from __future__ import annotations

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

WORD_BANK = [
    "Fire",
    "Water",
    "Earth",
    "Air",
    "Sand",
    "Electricity",
    "Steam",
    "Stone",
    "Cloud",
    "Plant",
    "Metal",
    "Glass",
    "Lightning",
    "Dust",
]

# Hand-tuned recipes for a few satisfying combinations.
COMBINATIONS = {
    ("Fire", "Water"): "Steam",
    ("Earth", "Water"): "Plant",
    ("Air", "Water"): "Cloud",
    ("Earth", "Fire"): "Lava",
    ("Air", "Fire"): "Smoke",
    ("Air", "Earth"): "Dust",
    ("Fire", "Stone"): "Metal",
    ("Fire", "Sand"): "Glass",
    ("Cloud", "Electricity"): "Lightning",
}


def combine_words(first: str, second: str) -> str:
    key = (first, second)
    reverse_key = (second, first)

    if key in COMBINATIONS:
        return COMBINATIONS[key]
    if reverse_key in COMBINATIONS:
        return COMBINATIONS[reverse_key]

    # Fallback keeps gameplay flowing for unknown pairs.
    return f"{first}-{second}"


@app.get("/")
def index() -> str:
    return render_template("index.html", words=WORD_BANK)


@app.post("/api/combine")
def combine() -> tuple:
    payload = request.get_json(silent=True) or {}
    first = str(payload.get("first", "")).strip()
    second = str(payload.get("second", "")).strip()

    if not first or not second:
        return jsonify({"error": "Both words are required."}), 400

    result = combine_words(first, second)
    return jsonify({"result": result})


if __name__ == "__main__":
    app.run(debug=True)
