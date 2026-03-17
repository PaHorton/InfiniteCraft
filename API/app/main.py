from fastapi import FastAPI

from app.api.routes import router
from app.config import logger
from app.db.database import initialize_database

app = FastAPI(title="Technic Craft API")


@app.on_event("startup")
def on_startup() -> None:
    try:
        initialize_database()
        logger.info("Postgres object and combination cache initialized successfully")
    except Exception:
        logger.exception("Failed to initialize Postgres object and combination cache")
        raise


app.include_router(router)
