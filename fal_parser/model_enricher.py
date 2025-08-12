from fal_parser.price.main import enrich_with_cost
from fal_parser.settings_template import CATEGORY_SETTINGS_MAP


def enrich_models(models: list[dict]) -> list[dict]:
    enriched = []
    for model in models:
        category = model.get("category", "").lower()

        # Add settings based on category
        model["settings"] = CATEGORY_SETTINGS_MAP.get(category, {})

        # Add internal_cost and external_cost
        model = enrich_with_cost(model)

        enriched.append(model)

    return enriched
