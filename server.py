"""
Combined entry point: FastAPI (API) + Flask (web UI) in a single process.

FastAPI handles all /api/* routes.
Flask handles GET / (page render) via WSGIMiddleware mounted at root.
The Flask app imports from the `app` package (API/app/) which is added to
sys.path below before any other imports.
"""
import importlib.util
import os
import sys

# Make the `app` package (API/app/) importable as `app.*`.
_repo_root = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(_repo_root, "API"))

from app.main import app  # FastAPI app  # noqa: E402
from starlette.middleware.wsgi import WSGIMiddleware  # noqa: E402

# Load web/app.py as a module under a distinct name to avoid shadowing
# the `app` package that was just added to sys.path.
_flask_spec = importlib.util.spec_from_file_location(
    "flask_web",
    os.path.join(_repo_root, "web", "app.py"),
)
_flask_module = importlib.util.module_from_spec(_flask_spec)
_flask_spec.loader.exec_module(_flask_module)

# Mount Flask at root; FastAPI routes (registered earlier) take precedence.
app.mount("/", WSGIMiddleware(_flask_module.app))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
