from typing import Dict, List, Tuple, Optional, Any
import re

from fal_parser.constants import IMAGE_COST_RULES
from fal_parser.price import base


def _try_parse_pricing_override(text: Any) -> Optional[Dict]:
    """Parse image pricing from free-form text. Returns unified schema or None.

    Unified schema:
      {"unit": "USD", "per": "image"|"compute_second", "value": number|list[dict]}
    """
    if not isinstance(text, str) or not text.strip():
        return None

    s = base.strip_markdown_money(text)

    # 1) Compute-second mentions (rare for image, but supported)
    per_sec = re.search(
        r"\$?(\d+\.\d+)\s*(?:/|per)\s*(?:compute_?second|compute\s*sec)\b",
        s,
        re.IGNORECASE,
    )
    if per_sec:
        try:
            price = float(per_sec.group(1))
            return {"unit": "USD", "value": price, "per": "compute_second"}
        except (ValueError, IndexError):
            pass

    # 2) Per-image with optional labeled tiers, e.g. default vs vector style
    #    Capture all "$X per image" mentions and try to associate labels nearby
    entries: List[Tuple[str, float]] = []
    for match in re.finditer(r"\$?(\d+\.\d+)\s*(?:/|per)\s*image\b", s, re.IGNORECASE):
        try:
            price = float(match.group(1))
        except (ValueError, IndexError):
            continue
        window = s[max(0, match.start() - 100) : match.end() + 100]
        label = ""
        if re.search(r"vector\s*style", window, re.IGNORECASE):
            label = "vector style"
        elif re.search(r"default", window, re.IGNORECASE):
            label = "default"
        entries.append((label, price))

    # Try to capture a vector-style price even if not followed by 'per image'
    # Find the price closest before the phrase 'vector style'
    vec_phrase = re.search(r"vector\s*style", s, re.IGNORECASE)
    def_match = re.search(r"\$?(\d+\.\d+)\s*(?:/|per)\s*image\b", s, re.IGNORECASE)

    if vec_phrase and def_match:
        try:
            default_price = float(def_match.group(1))
            vector_price = base.find_prev_money_before(s, "vector style", lookback=80)
            if vector_price is None:
                raise ValueError
            return {
                "unit": "USD",
                "value": [
                    {"type": "default", "value": default_price},
                    {"type": "vector style", "value": vector_price},
                ],
                "per": "image",
            }
        except Exception:
            pass

    # Normalize to two tiers if we detected vector style vs default, else single price
    if entries:
        # If we have exactly two prices and one of them is labeled 'vector style', set the other as 'default'.
        labeled = any(lab == "vector style" for lab, _ in entries)
        if labeled:
            norm: List[Dict] = []
            # ensure default and vector style both present
            default_price = None
            vector_price = None
            for lab, p in entries:
                if lab == "vector style":
                    vector_price = p
                else:
                    default_price = p
            if default_price is not None and vector_price is not None:
                return {
                    "unit": "USD",
                    "value": [
                        {"type": "default", "value": default_price},
                        {"type": "vector style", "value": vector_price},
                    ],
                    "per": "image",
                }
        # Fallback: single (or multiple unlabeled) price -> choose first as flat per-image
        return {"unit": "USD", "value": entries[0][1], "per": "image"}

    # 3) As a more generic catch-all, look for labeled tiers using base extractor with unit=image
    tiers = base.extract_resolution_tiers(s)
    image_tiers = [(lab, price) for lab, price, unit in tiers if unit == "image"]
    if image_tiers:
        # Try to find a 'vector style' among labels
        labeled = any("vector style" in lab for lab, _ in image_tiers)
        if labeled and len(image_tiers) >= 2:
            default_price = None
            vector_price = None
            for lab, p in image_tiers:
                if "vector style" in lab:
                    vector_price = p
                else:
                    default_price = p
            if default_price is not None and vector_price is not None:
                return {
                    "unit": "USD",
                    "value": [
                        {"type": "default", "value": default_price},
                        {"type": "vector style", "value": vector_price},
                    ],
                    "per": "image",
                }
        # Otherwise return the first price as flat per-image
        return {"unit": "USD", "value": image_tiers[0][1], "per": "image"}

    return None


def _from_constants(model_id: str) -> Optional[Dict]:
    """Get image pricing from constants based on model_id."""
    best_key = None
    for k in IMAGE_COST_RULES.keys():
        if k in model_id:
            if best_key is None or len(k) > len(best_key):
                best_key = k
    if not best_key:
        return None

    rule = IMAGE_COST_RULES[best_key]
    unit = rule.get("unit")
    value = rule.get("value")

    if unit == "megapixel":
        # Bill 2 MP at the given per-MP price
        total = round(2 * float(value), 6)
        return {
            "unit": "USD",
            "value": total,
            "per": "image",
            "meta": {"mp_billed": 2, "mp_mode": "max"},
        }
    elif unit in {"image", "compute_second"}:
        per = "image" if unit == "image" else "compute_second"
        return {"unit": "USD", "value": float(value), "per": per}

    return None


def calculate_internal_cost(model: Dict) -> Dict:
    """Image pricing calculation.

    Priority: pricingInfoOverride -> constants fallback.
    """
    if not isinstance(model, dict):
        raise TypeError("model must be a dict")

    model_id = (model.get("id") or "").lower()

    # 1) Try pricingInfoOverride
    parsed = _try_parse_pricing_override(model.get("pricingInfoOverride"))
    if parsed:
        return parsed

    # 2) Fallback to constants
    const_based = _from_constants(model_id)
    if const_based:
        return const_based

    # If still unknown, raise to surface missing mapping
    raise ValueError(
        f"Unable to determine image pricing for model id: {model.get('id')}"
    )
