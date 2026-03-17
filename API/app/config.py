import logging

import dotenv

dotenv.load_dotenv()

logger = logging.getLogger("uvicorn.error")

BASE_OBJECTS = (
    {"name": "int", "emoji": "🔢"},
    {"name": "float", "emoji": "🌊"},
    {"name": "double", "emoji": "2️⃣"},
    {"name": "char", "emoji": "🔤"},
    {"name": "bool", "emoji": "✅"},
    {"name": "void", "emoji": "🕳️"},
)
BASE_OBJECT_EMOJIS = {entry["name"]: entry["emoji"] for entry in BASE_OBJECTS}
UNKNOWN_INPUT_EMOJI = "🧪"
SUPPORTED_ENGINES = {"gemini", "digitalOcean"}
