from typing import Dict, List, Tuple, Optional, Any
import re

from fal_parser.constants import VIDEO_COST_RULES
from fal_parser.price import base


def _pairs_to_audio_list(pairs: List[Tuple[str, float]]) -> Optional[List[Dict]]:
    """Convert pairs of (label, price) to audio tier list if applicable."""
    audio_items = []
    found = False
    for lab, price in pairs:
        if not lab:
            continue
        if re.search(r"audio\s*on", lab, re.IGNORECASE):
            audio_items.append({"type": "audio on", "price": float(price)})
            found = True
        elif re.search(r"audio\s*off", lab, re.IGNORECASE):
            audio_items.append({"type": "audio off", "price": float(price)})
            found = True
    if found:
        # Ensure stable order: audio off first if both present
        audio_items.sort(key=lambda x: 0 if x["type"] == "audio off" else 1)
        return audio_items
    return None


def _frames_meta_from_text(ss: str) -> Optional[Dict[str, float]]:
    """Extract frames metadata from text if present."""
    return base.maybe_frames_meta(ss)


def _parse_explicit_per_second(s: str) -> Optional[Dict]:
    """Parse explicit per-second pricing like '$0.10 per second of video'."""
    pairs = base.extract_money_per_second(s)
    if not pairs:
        return None
    audio_list = _pairs_to_audio_list(pairs)
    if audio_list:
        return {"unit": "USD", "value": audio_list, "per": "1s_video"}
    items = []
    for lab, price in pairs:
        key_label = (lab or "").replace(" ", "")
        if key_label:
            items.append({"type": key_label, "price": float(price)})
    if items:
        return {"unit": "USD", "value": items, "per": "1s_video"}
    return {"unit": "USD", "value": float(pairs[0][1]), "per": "1s_video"}


def _parse_every_second_phrase_audio(s: str) -> Optional[Dict]:
    """Parse phrases like 'every second of video' with audio on/off tiers."""
    if not re.search(r"every\s+second\s+of\s+video", s, re.IGNORECASE):
        return None
    tiers = base.parse_audio_tiers(s)
    if tiers:
        items = []
        if "audio off" in tiers:
            items.append({"type": "audio off", "price": tiers["audio off"]})
        if "audio on" in tiers:
            items.append({"type": "audio on", "price": tiers["audio on"]})
        if items:
            return {"unit": "USD", "value": items, "per": "1s_video"}
    if re.search(r"audio\s*(on|off)", s, re.IGNORECASE):
        # Fallback: infer mapping by min/max if amounts present
        pairs = base.extract_money_per_second(s)
        amounts = sorted({float(pair) for _, pair in pairs}) if pairs else []
        if len(amounts) >= 2:
            return {
                "unit": "USD",
                "value": [
                    {"type": "audio off", "price": amounts[0]},
                    {"type": "audio on", "price": amounts[-1]},
                ],
                "per": "1s_video",
            }
    monies = [float(x) for x in re.findall(r"\$?(\d+\.\d+)", s)]
    if len(monies) >= 2:
        return {
            "unit": "USD",
            "value": [
                {"type": "audio off", "price": monies[0]},
                {"type": "audio on", "price": monies[1]},
            ],
            "per": "1s_video",
        }
    return None


def _parse_per5s_then_divide(s: str) -> Optional[Dict]:
    """Parse pricing like '5s video for $0.10' and convert to per-second."""
    per5_pairs = base.extract_per_5s_then_divide(s)
    if not per5_pairs:
        return None
    items = []
    for lab, price in per5_pairs:
        label = (lab or "").replace(" ", "")
        if label:
            items.append({"resolution": label, "price": float(price)})
    if items:

        def sort_key(x):
            match = re.search(r"(\d+)", x["resolution"]) or re.search(
                r"(\d+)", x["resolution"]
            )
            return int(match.group(1)) if match else 0

        items.sort(key=sort_key)
        return {"unit": "USD", "value": items, "per": "1s_video"}
    return {"unit": "USD", "value": float(per5_pairs[0][1]), "per": "1s_video"}


def _parse_grouped_5s(s: str) -> Optional[Dict]:
    """Parse grouped pricing like '$0.10 for 5p, $0.20 for 10p'."""
    if not re.search(r"\b5\s*s\b", s, re.IGNORECASE):
        return None
    grouped = []
    for match in re.finditer(
        r"\$?(\d+\.\d+)[^\n]{0,60}?(?:for|at)\s*(\d+\s*p)(?:\s*(?:,|and)\s*(\d+\s*p))?",
        s,
        re.IGNORECASE,
    ):
        try:
            per5 = float(match.group(1))
            pps = round(per5 / 5.0, 5)
            r1 = match.group(2).replace(" ", "")
            grouped.append((r1, pps))
            r2 = match.group(3)
            if r2:
                grouped.append((r2.replace(" ", ""), pps))
        except Exception:
            continue
    if not grouped:
        return None
    by_res = {}
    for res, price in grouped:
        by_res[res] = price
    items = [
        {"resolution": res, "price": float(price)} for res, price in by_res.items()
    ]

    def sort_key(x):
        match = re.search(r"(\d+)", x["resolution"]) or re.search(
            r"(\d+)", x["resolution"]
        )
        return int(match.group(1)) if match else 0

    items.sort(key=sort_key)
    return {"unit": "USD", "value": items, "per": "1s_video"}


def _parse_fixed_per_video(s: str) -> Optional[Dict]:
    """Parse fixed per-video pricing like '$0.50 per video'."""
    per_video_pairs = base.extract_fixed_per_video(s)
    if not per_video_pairs:
        return None
    items = []
    for lab, price in per_video_pairs:
        label = (lab or "").replace(" ", "")
        if label:
            items.append({"resolution": label, "price": float(price)})
    meta = base.maybe_frames_meta(s) or None
    if items:
        return {
            "unit": "USD",
            "value": items,
            "per": "video",
            **({"meta": meta} if meta else {}),
        }
    return {
        "unit": "USD",
        "value": float(per_video_pairs[0][1]),
        "per": "video",
        **({"meta": meta} if meta else {}),
    }


def _parse_at_resolution_per_video(s: str) -> Optional[Dict]:
    """Parse pricing like '$0.10 at 1080p' or '$0.20 at 720p'."""
    at_res: List[Tuple[str, float]] = []
    for match in re.finditer(r"\$?(\d+\.\d+)\s*at\s*(\d+\s*p)\b", s, re.IGNORECASE):
        try:
            at_res.append((match.group(2).replace(" ", ""), float(match.group(1))))
        except Exception:
            continue
    if not at_res:
        return None
    by = {}
    for res, price in at_res:
        by[res] = price
    items = [{"resolution": res, "price": price} for res, price in by.items()]

    def sort_key(x):
        match = re.search(r"(\d+)", x["resolution"]) or re.search(
            r"(\d+)", x["resolution"]
        )
        return -(int(match.group(1)) if match else 0)

    items.sort(key=sort_key)
    meta = _frames_meta_from_text(s)
    base.scale_external_to_internal_video(s, items=items)
    return {
        "unit": "USD",
        "value": items,
        "per": "video",
        **({"meta": meta} if meta else {}),
    }


def _parse_generic_resolution_tiers(s: str) -> Optional[Dict]:
    """Parse generic resolution tiers like audio on/off or 1080p, 720p, etc."""
    res_tiers = base.extract_resolution_tiers(s)
    if not res_tiers:
        return None
    per_sec_items: List[Dict] = []
    per_video_items: List[Dict] = []
    for lab, price, unit in res_tiers:
        norm_lab = (lab or "").replace(" ", "")
        if not norm_lab:
            continue
        if unit == "1s_video":
            if re.search(r"audio\s*(on|off)", norm_lab, re.IGNORECASE):
                if re.search(r"audio\s*off", norm_lab, re.IGNORECASE):
                    per_sec_items.append({"type": "audio off", "price": float(price)})
                else:
                    per_sec_items.append({"type": "audio on", "price": float(price)})
            else:
                per_sec_items.append({"type": norm_lab, "price": float(price)})
        elif unit == "video":
            per_video_items.append({"resolution": norm_lab, "price": float(price)})
        else:
            if re.search(r"\d+\s*p", norm_lab, re.IGNORECASE):
                per_video_items.append({"resolution": norm_lab, "price": float(price)})
    if per_sec_items:
        per_sec_items.sort(key=lambda x: 0 if x.get("type") == "audio off" else 1)
        return {"unit": "USD", "value": per_sec_items, "per": "1s_video"}
    if per_video_items:
        base.sort_resolution_items(per_video_items, descending=True)
        meta = _frames_meta_from_text(s)
        base.scale_external_to_internal_video(s, items=per_video_items)
        return {
            "unit": "USD",
            "value": per_video_items,
            "per": "video",
            **({"meta": meta} if meta else {}),
        }
    return None


def _parse_single_prices(s: str) -> Optional[Dict]:
    """Parse single prices like '$0.10 per second' or '$0.20 per video'."""
    m_per_sec = re.search(
        r"\$?(\d+\.\d+)\s*(?:/|per)\s*(?:sec|s|second)s?\b", s, re.IGNORECASE
    )
    if m_per_sec:
        try:
            return {
                "unit": "USD",
                "value": float(m_per_sec.group(1)),
                "per": "1s_video",
            }
        except (ValueError, IndexError):
            pass
    m_per_video = re.search(r"\$?(\d+\.\d+)\s*(?:/|per)\s*video\b", s, re.IGNORECASE)
    if m_per_video:
        try:
            val = float(m_per_video.group(1))
            meta = base.maybe_frames_meta(s) or None
            return {
                "unit": "USD",
                "value": val,
                "per": "video",
                **({"meta": meta} if meta else {}),
            }
        except (ValueError, IndexError):
            pass
    return None


def _try_parse_pricing_override(text: Any, model_id: str) -> Optional[Dict]:
    """Parse video pricing from free-form text. Returns unified schema or None.

    Unified schema:
      {"unit": "USD", "per": "1s_video"|"video",
       "value": number|list[dict], "meta": optional}
    """
    if not isinstance(text, str) or not text.strip():
        return None
    s = base.strip_markdown_money(text)

    # Orchestrate in priority order; early-return keeps nesting shallow.
    return (
        _parse_explicit_per_second(s)
        or _parse_every_second_phrase_audio(s)
        or _parse_per5s_then_divide(s)
        or _parse_grouped_5s(s)
        or _parse_fixed_per_video(s)
        or _parse_at_resolution_per_video(s)
        or _parse_generic_resolution_tiers(s)
        or _parse_single_prices(s)
    )


def _from_constants(model_id: str) -> Optional[Dict]:
    """Fallback to constants-based pricing based on model_id substring match."""
    best_key = None
    for k in VIDEO_COST_RULES.keys():
        if k in model_id:
            if best_key is None or len(k) > len(best_key):
                best_key = k
    if not best_key:
        return None

    rule = VIDEO_COST_RULES[best_key]
    unit = rule.get("unit")
    value = rule.get("value")

    if unit == "video_second":
        return {"unit": "USD", "value": float(value), "per": "1s_video"}
    elif unit == "video":
        return {"unit": "USD", "value": float(value), "per": "video"}

    return None


def calculate_internal_cost(model: Dict) -> Dict:
    """Video pricing calculation.
    Priority: pricingInfoOverride -> constants fallback.
    """
    if not isinstance(model, dict):
        raise TypeError("model must be a dict")

    model_id = (model.get("id") or "").lower()

    # Try pricingInfoOverride
    parsed = _try_parse_pricing_override(model.get("pricingInfoOverride"), model_id)
    if parsed:
        return parsed

    # Fallback to constants
    const_based = _from_constants(model_id)
    if const_based:
        return const_based

    # If still unknown, raise to surface missing mapping
    raise ValueError(
        f"Unable to determine video pricing for model id: {model.get('id')}"
    )
