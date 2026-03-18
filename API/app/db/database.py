import os
import unicodedata
from typing import Any

from fastapi import HTTPException
from sqlalchemy import Column, DateTime, ForeignKey, Integer, MetaData, String, Table, UniqueConstraint, create_engine, func, or_, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.config import BASE_OBJECTS, BASE_OBJECT_EMOJIS, UNKNOWN_INPUT_EMOJI, logger
from app.schemas import CombineResult

metadata = MetaData()
objects = Table(
    "objects",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(255), unique=True, nullable=False),
    Column("emoji", String(64), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)

combinations = Table(
    "combinations",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("first_object_id", Integer, ForeignKey("objects.id"), nullable=False),
    Column("second_object_id", Integer, ForeignKey("objects.id"), nullable=False),
    Column("result_object_id", Integer, ForeignKey("objects.id"), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    UniqueConstraint("first_object_id", "second_object_id", name="uq_combinations_inputs"),
)

db_engine = None


def get_database_engine():
    if db_engine is None:
        raise RuntimeError("Database engine is not initialized")
    return db_engine


def normalize_name_pair(first: str, second: str) -> str:
    left, right = sorted([first, second], key=lambda value: value.casefold())
    return f"{left}+{right}"


def _is_emoji_or_modifier(character: str) -> bool:
    return unicodedata.category(character) in {"So", "Sk", "Cf"}


def normalize_object_name(name: str) -> str:
    cleaned_name = " ".join(name.strip().split())

    while cleaned_name and _is_emoji_or_modifier(cleaned_name[0]):
        cleaned_name = cleaned_name[1:].lstrip()

    while cleaned_name and _is_emoji_or_modifier(cleaned_name[-1]):
        cleaned_name = cleaned_name[:-1].rstrip()

    return cleaned_name


def normalize_object_pair(first_object: dict[str, Any], second_object: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    if first_object["id"] <= second_object["id"]:
        return first_object, second_object
    return second_object, first_object


def get_default_emoji(name: str) -> str:
    return BASE_OBJECT_EMOJIS.get(name, UNKNOWN_INPUT_EMOJI)


def initialize_database() -> None:
    global db_engine

    postgres_url = os.environ.get("DO_POSTGRES_URL")
    if not postgres_url:
        raise RuntimeError("Missing required environment variable DO_POSTGRES_URL")

    db_engine = create_engine(postgres_url, pool_pre_ping=True)
    with db_engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    metadata.create_all(get_database_engine())
    seed_base_objects()


def get_object_by_name(connection, name: str):
    normalized_name = normalize_object_name(name)
    query = select(objects.c.id, objects.c.name, objects.c.emoji).where(objects.c.name == normalized_name)
    return connection.execute(query).mappings().first()


def get_object_by_canonical_name(connection, name: str):
    normalized_name = normalize_object_name(name)
    exact_match = get_object_by_name(connection, normalized_name)
    if exact_match is not None:
        return exact_match

    query = select(objects.c.id, objects.c.name, objects.c.emoji).where(func.lower(objects.c.name) == normalized_name.casefold())
    return connection.execute(query).mappings().first()


def ensure_object(connection, name: str, emoji: str, overwrite_emoji: bool = False):
    normalized_name = normalize_object_name(name)
    normalized_emoji = emoji.strip() or get_default_emoji(normalized_name)

    statement = pg_insert(objects).values(name=normalized_name, emoji=normalized_emoji)
    if overwrite_emoji:
        statement = statement.on_conflict_do_update(
            index_elements=[objects.c.name],
            set_={
                "emoji": normalized_emoji,
                "updated_at": func.now(),
            },
        )
    else:
        statement = statement.on_conflict_do_nothing(index_elements=[objects.c.name])

    connection.execute(statement)
    stored_object = get_object_by_name(connection, normalized_name)
    if stored_object is None:
        raise RuntimeError(f"Failed to load object after upsert: {normalized_name}")

    return stored_object


def seed_base_objects(connection=None) -> None:
    if connection is None:
        with get_database_engine().begin() as transactional_connection:
            seed_base_objects(transactional_connection)
        return

    for base_object in BASE_OBJECTS:
        ensure_object(connection, base_object["name"], base_object["emoji"])


def reset_database() -> dict[str, int]:
    with get_database_engine().begin() as connection:
        deleted_combinations = connection.execute(combinations.delete()).rowcount or 0
        deleted_objects = connection.execute(objects.delete()).rowcount or 0
        seed_base_objects(connection)

    return {
        "deleted_combinations": deleted_combinations,
        "deleted_objects": deleted_objects,
        "seeded_objects": len(BASE_OBJECTS),
    }


def resolve_input_objects(connection, first: str, second: str, allow_unknown_inputs: bool):
    first_object = get_object_by_name(connection, first)
    second_object = get_object_by_name(connection, second)

    missing_names = []
    if first_object is None:
        missing_names.append(first)
    if second_object is None and second != first:
        missing_names.append(second)
    elif second_object is None and second == first and first_object is not None:
        second_object = first_object

    if missing_names and not allow_unknown_inputs:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown input objects: {', '.join(missing_names)}",
        )

    if first_object is None:
        first_object = ensure_object(connection, first, get_default_emoji(first))
    if second_object is None:
        if second == first:
            second_object = first_object
        else:
            second_object = ensure_object(connection, second, get_default_emoji(second))

    return first_object, second_object


def get_combination_result(connection, first_object, second_object) -> CombineResult | None:
    left_object, right_object = normalize_object_pair(first_object, second_object)
    result_objects = objects.alias("result_objects")
    query = (
        select(
            result_objects.c.name.label("name"),
            result_objects.c.emoji.label("emoji"),
        )
        .select_from(
            combinations.join(
                result_objects,
                combinations.c.result_object_id == result_objects.c.id,
            )
        )
        .where(combinations.c.first_object_id == left_object["id"])
        .where(combinations.c.second_object_id == right_object["id"])
    )

    row = connection.execute(query).mappings().first()
    if row is None:
        return None

    return CombineResult(name=row["name"], emoji=row["emoji"])


def lookup_combination(first: str, second: str, allow_unknown_inputs: bool) -> CombineResult | None:
    with get_database_engine().begin() as connection:
        first_object, second_object = resolve_input_objects(connection, first, second, allow_unknown_inputs)
        return get_combination_result(connection, first_object, second_object)


def list_all_objects():
    query = (
        select(
            objects.c.id,
            objects.c.name,
            objects.c.emoji,
            objects.c.created_at,
            objects.c.updated_at,
        )
        .order_by(objects.c.id.asc())
    )

    with get_database_engine().connect() as connection:
        rows = connection.execute(query).mappings().all()

    return [
        {
            "id": row["id"],
            "name": row["name"],
            "emoji": row["emoji"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
        for row in rows
    ]


def get_recipes_for_object_name(object_name: str):
    with get_database_engine().connect() as connection:
        target_object = get_object_by_name(connection, object_name)
        if target_object is None:
            raise HTTPException(status_code=404, detail=f"Unknown object: {object_name}")

        first_objects = objects.alias("first_objects")
        second_objects = objects.alias("second_objects")
        result_objects = objects.alias("result_objects")
        query = (
            select(
                combinations.c.id.label("combination_id"),
                first_objects.c.id.label("first_id"),
                first_objects.c.name.label("first_name"),
                first_objects.c.emoji.label("first_emoji"),
                second_objects.c.id.label("second_id"),
                second_objects.c.name.label("second_name"),
                second_objects.c.emoji.label("second_emoji"),
                result_objects.c.id.label("result_id"),
                result_objects.c.name.label("result_name"),
                result_objects.c.emoji.label("result_emoji"),
                combinations.c.created_at,
                combinations.c.updated_at,
            )
            .select_from(
                combinations
                .join(first_objects, combinations.c.first_object_id == first_objects.c.id)
                .join(second_objects, combinations.c.second_object_id == second_objects.c.id)
                .join(result_objects, combinations.c.result_object_id == result_objects.c.id)
            )
            .where(
                or_(
                    combinations.c.first_object_id == target_object["id"],
                    combinations.c.second_object_id == target_object["id"],
                    combinations.c.result_object_id == target_object["id"],
                )
            )
            .order_by(
                first_objects.c.name.asc(),
                second_objects.c.name.asc(),
                result_objects.c.name.asc(),
            )
        )

        rows = connection.execute(query).mappings().all()

    recipes = []
    for row in rows:
        involves_as = []
        if row["first_id"] == target_object["id"] or row["second_id"] == target_object["id"]:
            involves_as.append("input")
        if row["result_id"] == target_object["id"]:
            involves_as.append("result")

        recipes.append(
            {
                "combination_id": row["combination_id"],
                "first": {
                    "id": row["first_id"],
                    "name": row["first_name"],
                    "emoji": row["first_emoji"],
                },
                "second": {
                    "id": row["second_id"],
                    "name": row["second_name"],
                    "emoji": row["second_emoji"],
                },
                "result": {
                    "id": row["result_id"],
                    "name": row["result_name"],
                    "emoji": row["result_emoji"],
                },
                "involves_as": involves_as,
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
        )

    return {
        "object": {
            "id": target_object["id"],
            "name": target_object["name"],
            "emoji": target_object["emoji"],
        },
        "recipes": recipes,
    }


def persist_combination_result(first: str, second: str, generated_result: CombineResult) -> CombineResult:
    with get_database_engine().begin() as connection:
        first_object, second_object = resolve_input_objects(connection, first, second, allow_unknown_inputs=False)
        left_object, right_object = normalize_object_pair(first_object, second_object)
        result_object = get_object_by_canonical_name(connection, generated_result.name)
        if result_object is None:
            result_object = ensure_object(
                connection,
                generated_result.name,
                generated_result.emoji,
                overwrite_emoji=False,
            )

        statement = pg_insert(combinations).values(
            first_object_id=left_object["id"],
            second_object_id=right_object["id"],
            result_object_id=result_object["id"],
        )
        statement = statement.on_conflict_do_nothing(
            index_elements=[combinations.c.first_object_id, combinations.c.second_object_id],
        )
        connection.execute(statement)

        stored_result = get_combination_result(connection, left_object, right_object)
        if stored_result is None:
            raise RuntimeError("Failed to load stored combination after write")

        return stored_result
