from __future__ import annotations

import json
import os
from urllib import error, parse, request as urlrequest

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

BACKEND_BASE_URL = os.getenv("BACKEND_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
BACKEND_TIMEOUT_SECONDS = 10


class BackendError(RuntimeError):
    pass


def _normalize_object(raw: dict) -> dict[str, str]:
    name = str(raw.get("name", "")).strip()
    emoji = str(raw.get("emoji", "")).strip()
    if not name:
        raise BackendError("Backend object missing name")
    return {"name": name, "emoji": emoji}


def _backend_get(path: str, params: dict[str, str] | None = None) -> dict:
    query = parse.urlencode(params or {})
    url = f"{BACKEND_BASE_URL}{path}"
    if query:
        url = f"{url}?{query}"

    try:
        with urlrequest.urlopen(url, timeout=BACKEND_TIMEOUT_SECONDS) as response:
            payload = response.read().decode("utf-8")
            return json.loads(payload)
    except error.HTTPError as exc:
        raise BackendError(f"Backend request failed with status {exc.code}") from exc
    except error.URLError as exc:
        raise BackendError("Could not reach backend service") from exc
    except json.JSONDecodeError as exc:
        raise BackendError("Backend returned invalid JSON") from exc


def get_available_words() -> list[dict[str, str]]:
    data = _backend_get("/api/objects")
    objects = data.get("objects", [])
    if not isinstance(objects, list):
        raise BackendError("Backend objects response is invalid")
    normalized_objects = []
    for obj in objects:
        if not isinstance(obj, dict):
            continue
        normalized_objects.append(_normalize_object(obj))
    return normalized_objects


def combine_words(first: str, second: str) -> dict[str, str]:
    data = _backend_get("/api/combine", {"first": first, "second": second})
    result = data.get("result")
    if not result:
        raise BackendError("Backend response missing combination result")

    if isinstance(result, dict):
        name = str(result.get("name", "")).strip()
        emoji = str(result.get("emoji", "")).strip()
        if not name:
            raise BackendError("Backend response missing result name")
        return {"name": name, "emoji": emoji}

    # Safety fallback for any legacy backend response shape.
    return {"name": str(result), "emoji": ""}


@app.get("/")
def index() -> str:
    try:
        objects = get_available_words()
        backend_error = None
    except BackendError as exc:
        objects = []
        backend_error = str(exc)

    return render_template("index.html", objects=objects, backend_error=backend_error)


@app.post("/api/combine")
def combine() -> tuple:
    payload = request.get_json(silent=True) or {}
    first = str(payload.get("first", "")).strip()
    second = str(payload.get("second", "")).strip()

    if not first or not second:
        return jsonify({"error": "Both words are required."}), 400

    try:
        result = combine_words(first, second)
    except BackendError as exc:
        return jsonify({"error": str(exc)}), 502

    return jsonify({"result": result})


if __name__ == "__main__":
    app.run(debug=True)
