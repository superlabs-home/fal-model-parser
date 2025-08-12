import json
import os
from typing import List, Dict, Any

from settings.config import FILTERED_MODELS_PATH, OUTPUT_DIR
from settings.logger import get_logger


def dump_internal_costs() -> None:
    logger = get_logger(__name__)
    if not os.path.exists(FILTERED_MODELS_PATH):
        raise FileNotFoundError(f"Filtered models not found: {FILTERED_MODELS_PATH}")

    with open(FILTERED_MODELS_PATH, "r", encoding="utf-8") as f:
        models: List[Dict[str, Any]] = json.load(f)

    rows = []
    for m in models:
        rows.append(
            {
                "id": m.get("id"),
                "pricingInfoOverride": m.get("pricingInfoOverride", {}),
                "internal_cost": m.get("internal_cost", {}),
            }
        )

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_path = os.path.join(OUTPUT_DIR, "internal_costs.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)

    logger.info(f"✅ Wrote {len(rows)} items to {out_path}")


if __name__ == "__main__":
    dump_internal_costs()
