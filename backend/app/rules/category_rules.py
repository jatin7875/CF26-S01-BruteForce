CATEGORY_COMPATIBILITY: dict[str, set[str]] = {
    "TRAFFIC": {"TRAFFIC", "WEATHER", "EMERGENCY", "CITIZEN", "TRANSPORT"},
    "WEATHER": {"WEATHER", "TRAFFIC", "EMERGENCY", "CITIZEN", "UTILITY", "TRANSPORT"},
    "EMERGENCY": {"EMERGENCY", "TRAFFIC", "WEATHER", "CITIZEN", "TRANSPORT", "UTILITY"},
    "CITIZEN": {"CITIZEN", "TRAFFIC", "WEATHER", "EMERGENCY", "UTILITY", "TRANSPORT"},
    "UTILITY": {"UTILITY", "CITIZEN", "WEATHER", "EMERGENCY"},
    "TRANSPORT": {"TRANSPORT", "TRAFFIC", "WEATHER", "EMERGENCY", "CITIZEN"},
}


def categories_compatible(incoming: str, existing: set[str]) -> bool:
    allowed = CATEGORY_COMPATIBILITY.get(incoming, {incoming})
    return any(category in allowed and incoming in CATEGORY_COMPATIBILITY.get(category, {category}) for category in existing)
