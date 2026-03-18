from fastapi import APIRouter, HTTPException

from app.config import SUPPORTED_ENGINES, logger
from app.db.database import (
    get_recipes_for_object_name,
    list_all_objects,
    lookup_combination,
    normalize_name_pair,
    persist_combination_result,
    reset_database,
)
from app.engines import generate_combination
from app.schemas import CombineBodyRequest

router = APIRouter()


async def _do_combine(first: str, second: str, engine: str, allow_unknown_inputs: bool):
    logger.info("Combining: %s + %s", first, second)
    pair_label = normalize_name_pair(first, second)

    if engine not in SUPPORTED_ENGINES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported engine: {engine}. Supported engines: gemini, digitalOcean",
        )

    try:
        cached_result = lookup_combination(first, second, allow_unknown_inputs)
    except HTTPException:
        raise
    except Exception:
        logger.exception("Database lookup failure for pair: %s", pair_label)
        raise HTTPException(status_code=500, detail="Database lookup failed")

    if cached_result is not None:
        logger.info("Combination hit for: %s", pair_label)
        result = cached_result
    else:
        logger.info("Generating result for: %s", pair_label)
        generated_result = generate_combination(first, second, engine)

        try:
            result = persist_combination_result(first, second, generated_result)
        except Exception:
            logger.exception("Database write failure for pair: %s", pair_label)
            raise HTTPException(status_code=500, detail="Database write failed")

    return {
        "first": first,
        "second": second,
        "result": result,
    }


@router.get("/api/combine")
async def combine(first: str, second: str, engine: str = "digitalOcean", allow_unknown_inputs: bool = False):
    return await _do_combine(first, second, engine, allow_unknown_inputs)


@router.post("/api/combine")
async def combine_body(req: CombineBodyRequest, engine: str = "digitalOcean"):
    """Browser-friendly JSON body endpoint used by the web UI."""
    return await _do_combine(req.first, req.second, engine, allow_unknown_inputs=False)


@router.get("/api/objects")
async def get_objects():
    try:
        all_objects = list_all_objects()
    except Exception:
        logger.exception("Failed to fetch objects")
        raise HTTPException(status_code=500, detail="Failed to fetch objects")

    return {
        "count": len(all_objects),
        "objects": all_objects,
    }


@router.get("/api/objects/{object_name}/recipes")
async def get_object_recipes(object_name: str):
    try:
        return get_recipes_for_object_name(object_name)
    except HTTPException:
        raise
    except Exception:
        logger.exception("Failed to fetch recipes for object: %s", object_name)
        raise HTTPException(status_code=500, detail="Failed to fetch object recipes")


@router.post("/api/reset")
async def reset() -> dict[str, int | str]:
    try:
        reset_result = reset_database()
    except Exception:
        logger.exception("Failed to reset database")
        raise HTTPException(status_code=500, detail="Database reset failed")

    logger.info(
        "Database reset completed: %s combinations deleted, %s objects deleted",
        reset_result["deleted_combinations"],
        reset_result["deleted_objects"],
    )
    return {
        "status": "ok",
        **reset_result,
    }
