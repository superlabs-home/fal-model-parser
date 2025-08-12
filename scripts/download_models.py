import requests
import json
import os
from settings.config import RAW_MODELS_PATH, DATA_DIR
from settings.logger import get_logger

URL = "https://fal.ai/api/models?tags=&type=&deprecated=false&pendingEnterprise=false&keywords=&sort=relevant"
logger = get_logger(__name__)


def download_models() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(RAW_MODELS_PATH), exist_ok=True)

    logger.info("Connecting to Fal.ai API …")
    response = requests.get(URL)
    response.raise_for_status()

    data = response.json()

    if isinstance(data, list):
        models = data
    elif isinstance(data, dict) and "models" in data:
        models = data["models"]
    elif isinstance(data, dict) and "items" in data and isinstance(data["items"], list):
        models = data["items"]
    else:
        raise ValueError("Unexpected response format from API")

    if not models:
        raise ValueError("Empty models list!")

    with open(RAW_MODELS_PATH, "w", encoding="utf-8") as f:
        json.dump(models, f, ensure_ascii=False, indent=2)

    logger.info("Downloaded %d models to %s", len(models), RAW_MODELS_PATH)


if __name__ == "__main__":
    try:
        download_models()
    except Exception as e:
        logger.error("Error during download: %s", e)
