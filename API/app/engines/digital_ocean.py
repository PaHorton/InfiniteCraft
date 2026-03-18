import json
import os

import requests

from app.config import logger
from app.schemas import CombineResult


def digital_ocean_combine(first: str, second: str) -> CombineResult:
    request = {
        "first": first,
        "second": second,
    }
    do_agent_key = os.environ.get("DO_AGENT_KEY")
    do_agent_url = os.environ.get("DO_AGENT_URL")
    response = requests.post(
        do_agent_url + "/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {do_agent_key}",
            "Content-Type": "application/json",
        },
        json={
            "messages": [
                {
                    "role": "user",
                    "content": json.dumps(request),
                }
            ]
        },
    )
    if response.status_code != 200:
        logger.error("DO API error: %s - %s", response.status_code, response.text)
        raise RuntimeError(f"DO API error: {response.status_code} - {response.text}")

    result = response.json()["choices"][0]["message"]["content"]
    try: 
        result_json = CombineResult.model_validate_json(result)
        return result_json
    except Exception as exc:
        logger.error("Failed to parse DO API response: %s", result)
        raise RuntimeError("Failed to parse DO API response") from exc