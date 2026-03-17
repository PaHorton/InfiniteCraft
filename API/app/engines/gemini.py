import google.genai as genai

from app.config import logger
from app.schemas import CombineResult

client = genai.Client()


def gemini_combine(first: str, second: str) -> CombineResult:
    combine_prompt = """You are the game engine for a crafting game.
    The theme of the game is technlogoy and programming and the elements are all related to that.
    Given two elements, respond with a single new element that results from combining them.
    Do your best to create a new element that instead of providing the same element as one of the inputs, creates a new one that is a combination of the two.
    The combination should be a logical combination of the two elements as well as an emoji that represents the result.
    For example, if two langauges are given combine them to provide a different language that is a combination of the two, or if a language and a framework are given combine them to provide a new framework that is a combination of the two.

    Element 1: {first}
    Element 2: {second}
    """
    response = client.models.generate_content(
        contents=combine_prompt.format(first=first, second=second),
        model="gemini-2.0-flash",
        config={
            "response_mime_type": "application/json",
            "response_json_schema": CombineResult.model_json_schema(),
        },
    )
    return CombineResult.model_validate_json(response.text)
