import re
from typing import List, Tuple, Dict, Optional


def strip_markdown_money(text: str) -> str:
    """Normalize pricing text.
    - remove markdown markers (** ` _)
    - normalize money formats: accept $0.4 and 0.4$
    - collapse spaces, lowercase
    """
    if not isinstance(text, str):
        return ""
    s = text
    s = re.sub(r"[\*`_]+", "", s)
    # swap 0.4$ -> $0.4
    s = re.sub(r"\b(\d+\.\d+)\$", r"$\1", s)
    # remove stray $ but keep before numbers: turn $ 0.4 -> $0.4
    s = re.sub(r"\$\s+(\d)", r"$\1", s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


Money = float
Label = str
Unit = str


def extract_money_per_second(text: str) -> List[Tuple[Label, Money]]:
    """Find per-second prices, optionally tied to a label (resolution/type).
    Returns list of (label_or_empty, price_per_sec).
    """
    s = strip_markdown_money(text)
    results = []

    # "$0.045/sec" or "$0.045 per second"
    for m in re.finditer(
        r"\$?(\d+\.\d+)\s*(?:/|per)\s*(?:sec|s|second)s?\b", s, re.IGNORECASE
    ):
        try:
            price = float(m.group(1))
            # try to capture nearby label like "at 768p" within 80 chars
            window = s[max(0, m.start() - 80) : m.end() + 80]
            lab = None
            m_res = re.search(r"at\s+(\d+\s*p)\b", window, re.IGNORECASE)
            if m_res:
                lab = m_res.group(1).replace(" ", "")
            else:
                m_typ = re.search(
                    r"\b(audio\s+on|audio\s+off|vector\s*style)\b",
                    window,
                    re.IGNORECASE,
                )
                if m_typ:
                    lab = m_typ.group(1)
            results.append((lab or "", price))
        except (ValueError, IndexError):
            continue
    return results


def extract_fixed_per_video(text: str) -> List[Tuple[Label, Money]]:
    """Find fixed per-video prices. Returns list of (label_or_empty, price)."""
    s = strip_markdown_money(text)
    results = []

    # "$0.40 per video"
    for m in re.finditer(r"\$?(\d+\.\d+)\s*(?:/|per)\s*video\b", s, re.IGNORECASE):
        try:
            price = float(m.group(1))
            # detect nearby resolution
            window = s[max(0, m.start() - 80) : m.end() + 80]
            lab = None
            m_res = re.search(r"(\d+\s*p)\b", window, re.IGNORECASE)
            lab = m_res.group(1).replace(" ", "") if m_res else ""
            results.append((lab, price))
        except (ValueError, IndexError):
            continue
    return results


def extract_per_5s_then_divide(text: str) -> List[Tuple[Label, Money]]:
    """Find prices stated for 5 seconds and convert to per-second.
    Returns (label, price_per_second).
    Accept minor typos like 'aditional' seconds in surrounding text.
    """
    s = strip_markdown_money(text)
    results = []

    # "$0.25 for 5s", "$0.25 / 5 sec", "$0.25 for a 5-second video"
    for m in re.finditer(
        r"\$?(\d+\.\d+)\s*(?:for|/)?\s*(?:a\s*)?5\s*[- ]?(?:s|sec|second)s?\b",
        s,
        re.IGNORECASE,
    ):
        try:
            per_video_5s = float(m.group(1))
            price = round(per_video_5s / 5.0, 5)
            # capture nearby resolution if present
            window = s[max(0, m.start() - 80) : m.end() + 80]
            m_res = re.search(r"(\d+\s*p)\b", window, re.IGNORECASE)
            lab = m_res.group(1).replace(" ", "") if m_res else ""
            results.append((lab, price))
        except (ValueError, IndexError):
            continue
    return results


def extract_resolution_tiers(text: str) -> List[Tuple[str, Money, Unit]]:
    """Extract labeled tiers like '720p: $0.04/sec' or '$0.04 at 720p'.
    Returns list of (label, price, unit), unit in {'1s_video','video','image'}.
    Accepts labels such as resolutions (360p) or types ('audio on', 'vector style').
    """
    s = strip_markdown_money(text)
    results = []

    # Pattern A: "<label>: $<price> (/sec|per video|per image)?"
    for m in re.finditer(
        r"([a-z0-9\-\s]+?)\s*:\s*\$?(\d+\.\d+)(?:\s*(?:/|per)\s*(sec|s|second|video|image))?",
        s,
        re.IGNORECASE,
    ):
        try:
            label = re.sub(r"\s+", " ", m.group(1)).strip()
            price = float(m.group(2))
            unit_raw = (m.group(3) or "").lower()
            unit = (
                "1s_video"
                if unit_raw in {"sec", "s", "second"}
                else (
                    "video"
                    if unit_raw == "video"
                    else ("image" if unit_raw == "image" else "image")
                )
            )
            # Normalize resolution like '768 p' -> '768p'
            label = label.replace(" p", "p")
            results.append((label, price, unit))
        except (ValueError, IndexError):
            continue

    # Pattern B: "$<price> at <label>" with unit variants
    for m in re.finditer(
        r"\$?(\d+\.\d+)\s*(?:/|per)?\s*(sec|s|second|video|image)?\b[^\n]{0,40}?\bat\s+([a-z0-9\-\s]+)\b",
        s,
        re.IGNORECASE,
    ):
        try:
            price = float(m.group(1))
            unit_raw = (m.group(2) or "").lower()
            unit = (
                "1s_video"
                if unit_raw in {"sec", "s", "second"}
                else (
                    "video"
                    if unit_raw == "video"
                    else ("image" if unit_raw == "image" else "image")
                )
            )
            label = re.sub(r"\s+", " ", m.group(3)).strip()
            label = label.replace(" p", "p")
            results.append((label, price, unit))
        except (ValueError, IndexError):
            continue

    # Deduplicate
    seen = set()
    uniq = []
    for t in results:
        key = (t[0], round(t[1], 6), t[2])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(t)
    return uniq


def maybe_frames_meta(text: str) -> Optional[Dict[str, float]]:
    """Infer frame-related meta from text in a tolerant, generic fashion.
    Captures:
    - '1.25x more frames' or '1.25x frames' or 'frame multiplier 1.25x'
    - '<num>% more frames' or '<num>% ... frames' (as multiplier over default)
    - 'default 16 frames' or 'default frames' (fallback 16)
    """
    s = strip_markdown_money(text)
    meta = {}

    # percent-based more frames => multiplier
    m_pct = re.search(
        r"(\d+(?:\.\d+)?)\s*%\s*more\s*frames", s, re.IGNORECASE
    ) or re.search(r"(\d+(?:\.\d+)?)\s*%[^\n]{0,12}frames", s, re.IGNORECASE)
    if m_pct:
        try:
            meta["frame_multiplier_over_default"] = 1.0 + float(m_pct.group(1)) / 100.0
        except (ValueError, IndexError):
            pass

    # x-based multiplier (various phrasings)
    if "frame_multiplier_over_default" not in meta:
        m_x = (
            re.search(r"(\d+(?:\.\d+)?)\s*x\s*more\b", s, re.IGNORECASE)
            or re.search(r"(\d+(?:\.\d+)?)\s*x[^\n]{0,10}frames", s, re.IGNORECASE)
            or re.search(r"frames[^\n]{0,10}(\d+(?:\.\d+)?)\s*x", s, re.IGNORECASE)
            or re.search(
                r"frame\s*multiplier[^\d]{0,10}(\d+(?:\.\d+)?)\s*x", s, re.IGNORECASE
            )
        )
        if m_x:
            try:
                meta["frame_multiplier_over_default"] = float(m_x.group(1))
            except (ValueError, IndexError):
                pass

    # default frames
    m_frames = re.search(r"default\s*(\d+)\s*frames", s, re.IGNORECASE) or re.search(
        r"(\d+)\s*frames[^\n]{0,10}(?:default|by\s*default)", s, re.IGNORECASE
    )
    if m_frames:
        try:
            meta["default_frames"] = int(m_frames.group(1))
        except (ValueError, IndexError):
            pass
    elif re.search(r"default\s*frames", s, re.IGNORECASE):
        meta["default_frames"] = 16

    return meta or None


def find_prev_money_before(
    text: str, phrase: str, lookback: int = 80
) -> Optional[float]:
    """Return the money amount immediately preceding a given phrase within lookback.
    Money formats like $0.4 or 0.4$ are supported via normalization.
    """
    s = strip_markdown_money(text)
    m = re.search(re.escape(phrase.lower()), s, re.IGNORECASE)
    if not m:
        return None
    start = max(0, m.start() - lookback)
    window = s[start : m.start()]
    monies = re.findall(r"\$?(\d+\.\d+)", window)
    try:
        return float(monies[-1]) if monies else None
    except (ValueError, IndexError):
        return None


def sort_resolution_items(items: List[Dict], descending: bool = True) -> None:
    """Sort in-place by numeric resolution (e.g., '720p'), descending by default."""

    def sort_key(x: Dict) -> int:
        label = x.get("resolution") or x.get("type") or ""
        match = re.search(r"(\d+)", str(label))
        return int(match.group(1)) if match else 0

    items.sort(key=sort_key, reverse=descending)


def parse_audio_tiers(text: str) -> Dict[str, float]:
    """Extract audio on/off pricing pairs from text, tolerant to ordering and phrasing."""
    s = strip_markdown_money(text)
    tiers = {}
    for match in re.finditer(
        r"\$?(\d+\.\d+)[^\n]{0,40}\((audio\s*on|audio\s*off)\)", s, re.IGNORECASE
    ):
        tiers[match.group(2).lower().replace("  ", " ")] = float(match.group(1))
    for match in re.finditer(
        r"(audio\s*on|audio\s*off)[^\n]{0,20}\$?(\d+\.\d+)", s, re.IGNORECASE
    ):
        tiers[match.group(1).lower().replace("  ", " ")] = float(match.group(2))
    for match in re.finditer(
        r"\$?(\d+\.\d+)[^\n]{0,20}(audio\s*on|audio\s*off)", s, re.IGNORECASE
    ):
        tiers[match.group(2).lower().replace("  ", " ")] = float(match.group(1))
    return tiers


def scale_external_to_internal_video(
    text: str, items: Optional[List[Dict]] = None, value: Optional[float] = None
) -> Optional[float]:
    """Heuristic scaler for per-video amounts when text implies public pricing.
    If "$1 ... approximately 5 times" is present, scale by 0.1 and round to 2 decimals.
    Returns possibly-updated scalar value; updates items in-place if provided.
    """
    s = strip_markdown_money(text)
    if re.search(
        r"for\s*\$?1\b[^\n]{0,80}\bapproximately\s*5\s*times", s, re.IGNORECASE
    ):
        if items is not None:
            for item in items:
                if "price" in item and isinstance(item["price"], (int, float)):
                    item["price"] = round(float(item["price"]) * 0.1 + 1e-12, 2)
        if value is not None:
            return round(float(value) * 0.1 + 1e-12, 2)
    # Always round outputs if provided
    if items is not None:
        for item in items:
            if "price" in item and isinstance(item["price"], (int, float)):
                item["price"] = round(float(item["price"]) + 1e-12, 2)
    if value is not None:
        return round(float(value) + 1e-12, 2)
    return value
