import logging
import os
import uvicorn
from fastapi import FastAPI, HTTPException
import google.genai as genai
import dotenv
import json
import requests
from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table, create_engine, func, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from pydantic import BaseModel, Field

dotenv.load_dotenv()

logger = logging.getLogger("uvicorn.error")
client = genai.Client()
app = FastAPI(title="Technic Craft API")

metadata = MetaData()
combinations = Table(
    "combinations",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("cache_key", String(512), unique=True, nullable=False),
    Column("first", String(255), nullable=False),
    Column("second", String(255), nullable=False),
    Column("item", String(255), nullable=False),
    Column("emoji", String(64), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)

db_engine = None

class CombineResult(BaseModel):
    item: str = Field(..., description="The result of combining the two elements")
    emoji: str = Field(..., description="An emoji representing the result")


def normalize_pair(first: str, second: str) -> tuple[str, str]:
    left, right = sorted([first, second], key=lambda value: value.casefold())
    return left, right


def make_cache_key(first: str, second: str) -> str:
    left, right = normalize_pair(first, second)
    return f"{left}+{right}"


def initialize_database() -> None:
    global db_engine

    postgres_url = os.environ.get("DO_POSTGRES_URL")
    if not postgres_url:
        raise RuntimeError("Missing required environment variable DO_POSTGRES_URL")

    db_engine = create_engine(postgres_url, pool_pre_ping=True)
    with db_engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    metadata.create_all(db_engine)


def get_cached_result(first: str, second: str) -> CombineResult | None:
    if db_engine is None:
        raise RuntimeError("Database engine is not initialized")

    cache_key = make_cache_key(first, second)
    query = select(combinations.c.item, combinations.c.emoji).where(combinations.c.cache_key == cache_key)

    with db_engine.connect() as connection:
        row = connection.execute(query).mappings().first()

    if row is None:
        return None

    return CombineResult(item=row["item"], emoji=row["emoji"])


def save_cached_result(first: str, second: str, result: CombineResult) -> None:
    if db_engine is None:
        raise RuntimeError("Database engine is not initialized")

    normalized_first, normalized_second = normalize_pair(first, second)
    cache_key = make_cache_key(first, second)

    statement = pg_insert(combinations).values(
        cache_key=cache_key,
        first=normalized_first,
        second=normalized_second,
        item=result.item,
        emoji=result.emoji,
    )
    statement = statement.on_conflict_do_update(
        index_elements=[combinations.c.cache_key],
        set_={
            "item": result.item,
            "emoji": result.emoji,
            "updated_at": func.now(),
        },
    )

    with db_engine.begin() as connection:
        connection.execute(statement)
    
def gemini_combine(first: str, second: str) -> CombineResult:
    COMBINE_PROMPT = """You are the game engine for a crafting game.
    The theme of the game is technlogoy and programming and the elements are all related to that.
    Given two elements, respond with a single new element that results from combining them.
    Do your best to create a new element that instead of providing the same element as one of the inputs, creates a new one that is a combination of the two.
    The combination should be a logical combination of the two elements as well as an emoji that represents the result.
    For example, if two langauges are given combine them to provide a different language that is a combination of the two, or if a language and a framework are given combine them to provide a new framework that is a combination of the two.

    Element 1: {first}
    Element 2: {second}
    """
    response = client.models.generate_content(
        contents = COMBINE_PROMPT.format(first=first, second=second),
        model = 'gemini-2.0-flash',
        config={
            "response_mime_type": "application/json",
            "response_json_schema": CombineResult.model_json_schema(),
        }
    )
    return CombineResult.model_validate_json(response.text)

def digital_ocean_combine(first: str, second: str) -> CombineResult:
    request = {
        "first": first,
        "second": second
    }
    DO_AGENT_KEY = os.environ.get("DO_AGENT_KEY")
    DO_AGENT_URL = os.environ.get("DO_AGENT_URL")
    response = requests.post(DO_AGENT_URL + "/api/v1/chat/completions", 
                        headers={
                            "Authorization": f"Bearer {DO_AGENT_KEY}",
                            "Content-Type": "application/json"
                        },
                        json = {
                            "messages" : [
                                {
                                    "role": "user",
                                    "content": json.dumps(request)
                                }
                            ]
                        })
    if response.status_code != 200:
        logger.error("DO API error: %s - %s", response.status_code, response.text)
        raise Exception(f"DO API error: {response.status_code} - {response.text}")
    result = response.json()['choices'][0]['message']['content']
    return CombineResult.model_validate_json(result)


@app.on_event("startup")
def on_startup() -> None:
    try:
        initialize_database()
        logger.info("Postgres cache initialized successfully")
    except Exception:
        logger.exception("Failed to initialize Postgres cache")
        raise


@app.get("/api/combine")
async def combine(first: str, second: str, engine: str = "gemini"):
    logger.info("Combining: %s + %s", first, second)
    cache_key = make_cache_key(first, second)

    try:
        cached_result = get_cached_result(first, second)
    except Exception:
        logger.exception("Database read failure for key: %s", cache_key)
        raise HTTPException(status_code=500, detail="Database cache read failed")

    if cached_result is not None:
        logger.info("Cache hit for: %s", cache_key)
        result = cached_result
    else:
        logger.info("Generating result for: %s", cache_key)
        if engine == "gemini":
            logger.info("Using Gemini engine")
            result = gemini_combine(first, second)
        elif engine == "digitalOcean":
            logger.info("Using Digital Ocean engine")
            result = digital_ocean_combine(first, second)
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported engine: {engine}. Supported engines: gemini, digitalOcean",
            )

        try:
            save_cached_result(first, second, result)
        except Exception:
            logger.exception("Database write failure for key: %s", cache_key)
            raise HTTPException(status_code=500, detail="Database cache write failed")
    
    return {
        "first": first,
        "second": second,
        "result": result,
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)