def build_search_query(location: str, category: str, keyword: str = "") -> str:
    """
    Build a clean text search query from location, category, and optional keyword.
    """
    parts = []
    if keyword and keyword.strip():
        parts.append(keyword.strip())
    if category and category.strip() and category != "Custom business category":
        parts.append(category.strip())
    if location and location.strip():
        parts.append(f"in {location.strip()}")
    return " ".join(parts).strip()


def km_to_meters(km: int | float) -> float:
    """Convert kilometers to meters (clamped to Google Places 50,000m max)."""
    meters = float(km) * 1000.0
    return min(max(meters, 100.0), 50000.0)
