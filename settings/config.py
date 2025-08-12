import os
from pathlib import Path

# Absolute path to the root of the project
ROOT_DIR = os.path.abspath(Path(__file__).resolve().parent.parent)

# Folders
DATA_DIR = os.path.join(ROOT_DIR, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
OUTPUT_DIR = os.path.join(DATA_DIR, "output")

# Files
RAW_MODELS_PATH = os.path.join(RAW_DIR, "all_models_raw.json")
FILTERED_MODELS_PATH = os.path.join(OUTPUT_DIR, "filtered_models.json")
MODELS_WITH_PRICE_PATH = os.path.join(OUTPUT_DIR, "models_with_cost.json")
