from typing import Dict, Any, List
import math

from fal_parser.price import image, video


def calculate_internal_cost(model: Dict) -> Dict:
    """
    Returns { "unit": "USD", "per": <"image"|"1s_video"|"video"|"compute_second">,
              "value": <number|list[dict]>, "meta": <optional dict> }
    """
    if not isinstance(model, dict):
        raise TypeError("model must be a dict")

    category = (model.get("category") or "").strip().lower()

    if category in {"text-to-image", "image-to-image"}:
        return image.calculate_internal_cost(model)

    if category in {"text-to-video", "image-to-video"}:
        return video.calculate_internal_cost(model)

    # Unknown category: surface a clear error to callers/tests
    raise ValueError(f"Unsupported category: {category}")


def _ceil_to_cent(value: float) -> float:
    """Ceil to nearest cent (2 decimal places)"""
    try:
        return math.ceil(float(value) * 100.0) / 100.0
    except Exception:
        return float(value)


def _apply_markup(value: float) -> float:
    """Apply 15% markup and ceil to nearest cent."""
    return _ceil_to_cent(float(value) * 1.15)


def calculate_external_cost(internal: Dict) -> Dict:
    """Apply 15% markup and ceil to nearest cent.

    Supports both numeric values and tier lists with either 'price' or 'value' keys.
    Returns the same shape with updated numbers.
    """
    if not isinstance(internal, dict):
        raise TypeError("internal must be a dict")

    unit = internal.get("unit", "USD")
    per = internal.get("per")
    val = internal.get("value")

    if isinstance(val, (int, float)):
        return {"unit": unit, "value": _apply_markup(float(val)), "per": per}

    if isinstance(val, list):
        out_list: List[Dict[str, Any]] = []
        for item in val:
            if not isinstance(item, dict):
                continue
            # Prefer 'price' if present; else support 'value'
            if "price" in item:
                new_item = dict(item)
                new_item["price"] = _apply_markup(float(item["price"]))
                out_list.append(new_item)
            elif "value" in item:
                new_item = dict(item)
                new_item["value"] = _apply_markup(float(item["value"]))
                out_list.append(new_item)
        return {"unit": unit, "value": out_list, "per": per}

    # Fallback: return as-is if unrecognized shape
    return {"unit": unit, "value": val, "per": per}


def enrich_with_cost(model: Dict) -> Dict:
    """Compute and attach internal and external cost to model dict."""
    internal = calculate_internal_cost(model)
    external = calculate_external_cost(internal)
    enriched = dict(model)
    enriched["internal_cost"] = internal
    enriched["external_cost"] = external
    return enriched
