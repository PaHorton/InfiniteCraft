from __future__ import annotations

import os

from flask import Flask, render_template

app = Flask(__name__)


@app.get("/")
def index() -> str:
    backend_error = None
    objects = []
    try:
        from app.db.database import list_all_objects  # app package is on sys.path via server.py
        rows = list_all_objects()
        objects = [{"name": r["name"], "emoji": r["emoji"]} for r in rows]
    except Exception as exc:
        backend_error = str(exc)

    return render_template("index.html", objects=objects, backend_error=backend_error)


if __name__ == "__main__":
    app.run(debug=True)
