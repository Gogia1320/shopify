"""
Trip Budget Calculator Tool
============================
Estimates total trip cost for a given destination, duration, and travel style.
Uses preset per-day cost tables — swap for a real pricing API in production.
"""


# ---------------------------------------------------------------------------
# Per-day cost estimates (USD) by travel style
# ---------------------------------------------------------------------------
_COST_PROFILES: dict[str, dict[str, float]] = {
    "budget": {
        "accommodation": 30.0,
        "food": 20.0,
        "transport": 10.0,
        "activities": 15.0,
    },
    "mid_range": {
        "accommodation": 100.0,
        "food": 50.0,
        "transport": 30.0,
        "activities": 40.0,
    },
    "luxury": {
        "accommodation": 300.0,
        "food": 120.0,
        "transport": 80.0,
        "activities": 100.0,
    },
}

# Optional destination multipliers (1.0 = baseline)
_DESTINATION_MULTIPLIERS: dict[str, float] = {
    "tokyo": 1.30,
    "paris": 1.25,
    "london": 1.35,
    "new york": 1.40,
    "bangkok": 0.70,
    "bali": 0.65,
    "dubai": 1.20,
    "rome": 1.10,
    "sydney": 1.25,
    "istanbul": 0.75,
    "barcelona": 1.10,
    "singapore": 1.30,
    "mumbai": 0.55,
    "cairo": 0.50,
    "cape town": 0.60,
    "mexico city": 0.65,
    "rio de janeiro": 0.70,
    "zurich": 1.50,
    "amsterdam": 1.20,
    "seoul": 1.05,
}


def calculate_trip_budget(
    destination: str,
    num_days: int,
    travel_style: str,
) -> dict:
    """Estimate the total trip budget broken down by category.

    Args:
        destination:  Name of the travel destination (e.g. "Paris").
        num_days:     Number of days for the trip (must be >= 1).
        travel_style: One of "budget", "mid_range", or "luxury".

    Returns:
        A dict with the following keys:
            - destination        (str)
            - num_days           (int)
            - travel_style       (str)
            - daily_breakdown    (dict): per-day costs by category
            - total_breakdown    (dict): total costs by category
            - total              (float): grand total for the trip
            - currency           (str): always "USD"
            - destination_multiplier (float): cost-of-living multiplier applied

    Raises:
        ValueError: If travel_style is invalid or num_days < 1.
    """
    travel_style = travel_style.lower().strip().replace(" ", "_")
    if travel_style not in _COST_PROFILES:
        raise ValueError(
            f"Invalid travel_style '{travel_style}'. "
            f"Choose from: {', '.join(_COST_PROFILES)}"
        )
    if num_days < 1:
        raise ValueError("num_days must be at least 1.")

    profile = _COST_PROFILES[travel_style]
    multiplier = _DESTINATION_MULTIPLIERS.get(destination.lower().strip(), 1.0)

    daily_breakdown: dict[str, float] = {
        category: round(float(float(cost) * multiplier), 2)
        for category, cost in profile.items()
    }

    total_breakdown: dict[str, float] = {
        category: round(float(cost * num_days), 2)
        for category, cost in daily_breakdown.items()
    }
    grand_total = round(float(sum(total_breakdown.values())), 2)

    return {
        "destination": destination,
        "num_days": num_days,
        "travel_style": travel_style,
        "daily_breakdown": daily_breakdown,
        "total_breakdown": total_breakdown,
        "total": grand_total,
        "currency": "USD",
        "destination_multiplier": multiplier,
    }
