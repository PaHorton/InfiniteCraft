import logging
import os
import uvicorn
from fastapi import FastAPI
import google.genai as genai
import dotenv
import json
import requests
from pydantic import BaseModel, Field

dotenv.load_dotenv()

logger = logging.getLogger("uvicorn.error")
client = genai.Client()
app = FastAPI(title="Technic Craft API")
cache = {}

class CombineResult(BaseModel):
    item: str = Field(..., description="The result of combining the two elements")
    emoji: str = Field(..., description="An emoji representing the result")
    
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


@app.get("/combine")
async def combine(first: str, second: str, engine: str = "gemini"):
    logger.info("Combining: %s + %s", first, second)
    key = f"{first}+{second}"
    if key in cache:
        logger.info("Cache hit for: %s", key)
        result = cache[key]
    
    else:
        logger.info("Generating result for: %s", key)
        if engine == "gemini":
            logger.info("Using Gemini engine")
            result = gemini_combine(first, second)
        elif engine == "digitalOcean":
            logger.info("Using Digital Ocean engine")
            result = digital_ocean_combine(first, second)
        else:
            return {
                "error": f"Unsupported engine: {engine}. Supported engines: gemini"
            }, 400

        cache[key] = result
    
    return {
        "first": first,
        "second": second,
        "result": result,
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)