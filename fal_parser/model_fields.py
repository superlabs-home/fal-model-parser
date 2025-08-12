def enrich_base_fields(model):
    return {
        **model,
        "visible": True,
        "internal_name": model["id"],
        "settings": {},
        "internal_cost": {},
        "external_cost": {},
    }
