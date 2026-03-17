from app.config import logger
from app.engines.digital_ocean import digital_ocean_combine
from app.engines.gemini import gemini_combine
from app.schemas import CombineResult


def generate_combination(first: str, second: str, engine: str) -> CombineResult:
    if engine == "gemini":
        logger.info("Using Gemini engine")
        return gemini_combine(first, second)
    if engine == "digitalOcean":
        logger.info("Using Digital Ocean engine")
        return digital_ocean_combine(first, second)
    raise ValueError(f"Unsupported engine: {engine}")
