"""
Day Plan Generator Tool
========================
Builds a structured single-day itinerary with time slots and estimated costs
that fit within the given per-day budget.
"""

import random


# ---------------------------------------------------------------------------
# Activity pool — keyed by interest category
# ---------------------------------------------------------------------------
_ACTIVITY_POOL: dict[str, list[dict]] = {
    "museums": [
        {"name": "Visit National Museum", "duration_hrs": 2.5, "cost_pct": 0.12},
        {"name": "Explore Art Gallery", "duration_hrs": 2.0, "cost_pct": 0.10},
        {"name": "Tour History Museum", "duration_hrs": 2.0, "cost_pct": 0.08},
    ],
    "food": [
        {"name": "Street Food Walking Tour", "duration_hrs": 2.0, "cost_pct": 0.15},
        {"name": "Local Market Visit & Tasting", "duration_hrs": 1.5, "cost_pct": 0.10},
        {"name": "Cooking Class Experience", "duration_hrs": 3.0, "cost_pct": 0.18},
    ],
    "adventure": [
        {"name": "Hiking / Nature Trail", "duration_hrs": 3.0, "cost_pct": 0.05},
        {"name": "Water Sports Session", "duration_hrs": 2.5, "cost_pct": 0.20},
        {"name": "Zip-lining Adventure", "duration_hrs": 2.0, "cost_pct": 0.15},
    ],
    "culture": [
        {"name": "Visit Historic Temple / Church", "duration_hrs": 1.5, "cost_pct": 0.05},
        {"name": "Traditional Dance / Music Show", "duration_hrs": 2.0, "cost_pct": 0.12},
        {"name": "Guided Old-Town Walking Tour", "duration_hrs": 2.5, "cost_pct": 0.08},
    ],
    "shopping": [
        {"name": "Explore Local Bazaar / Mall", "duration_hrs": 2.0, "cost_pct": 0.15},
        {"name": "Souvenir Shopping Stroll", "duration_hrs": 1.5, "cost_pct": 0.10},
    ],
    "nightlife": [
        {"name": "Rooftop Bar Experience", "duration_hrs": 2.0, "cost_pct": 0.12},
        {"name": "Night City Tour", "duration_hrs": 2.5, "cost_pct": 0.10},
    ],
    "nature": [
        {"name": "Botanical Garden Visit", "duration_hrs": 2.0, "cost_pct": 0.05},
        {"name": "Scenic Viewpoint Excursion", "duration_hrs": 2.5, "cost_pct": 0.08},
        {"name": "Beach / Lake Relaxation", "duration_hrs": 3.0, "cost_pct": 0.03},
    ],
    "photography": [
        {"name": "Golden-Hour Photo Walk", "duration_hrs": 2.0, "cost_pct": 0.03},
        {"name": "Landmark Photography Tour", "duration_hrs": 2.5, "cost_pct": 0.06},
    ],
}

# Default fallback activities
_DEFAULT_ACTIVITIES: list[dict] = [
    {"name": "Free City Walking Tour", "duration_hrs": 2.0, "cost_pct": 0.02},
    {"name": "Visit a Local Park", "duration_hrs": 1.5, "cost_pct": 0.01},
    {"name": "Explore Downtown Area", "duration_hrs": 2.0, "cost_pct": 0.05},
]


def generate_day_plan(
    destination: str,
    day_number: int,
    interests: list[str],
    budget_per_day: float,
) -> dict:
    """Generate a structured single-day itinerary.

    Args:
        destination:    Name of the travel destination (e.g. "Paris").
        day_number:     Which day of the trip this plan covers (1-indexed).
        interests:      List of interest categories (e.g. ["museums", "food"]).
        budget_per_day: Maximum spend for this day in USD.

    Returns:
        A dict with the following keys:
            - destination      (str)
            - day_number       (int)
            - activities       (list[dict]): ordered list of activities, each with
                  time_slot, activity, duration_hrs, estimated_cost
            - total_estimated_cost (float)
            - budget_per_day       (float)
            - within_budget        (bool)
    """
    # ---- Collect candidate activities from the user's interests ----------
    candidates: list[dict] = []
    for interest in interests:
        key = interest.lower().strip()
        if key in _ACTIVITY_POOL:
            candidates.extend(_ACTIVITY_POOL[key])

    # Fallback if no matching interests
    if not candidates:
        candidates = list(_DEFAULT_ACTIVITIES)

    # Shuffle to add variety across days
    random.seed(day_number * hash(destination) % 2**31)
    random.shuffle(candidates)

    # ---- Build schedule (08:00 – 21:00, ~13 hrs available) ---------------
    schedule: list[dict] = []
    current_hour = 8.0  # start at 08:00
    total_cost = 0.0

    # Add breakfast
    breakfast_cost = round(budget_per_day * 0.08, 2)
    schedule.append({
        "time_slot": "08:00 – 09:00",
        "activity": f"Breakfast at a local café in {destination}",
        "duration_hrs": 1.0,
        "estimated_cost": breakfast_cost,
    })
    current_hour += 1.0
    total_cost += breakfast_cost

    # Fill the day with activities
    for act in candidates:
        if current_hour + act["duration_hrs"] > 20.0:
            break  # leave room for dinner
        end_hr = current_hour + act["duration_hrs"]
        cost = round(budget_per_day * act["cost_pct"], 2)

        # Skip if it would bust the budget
        if total_cost + cost > budget_per_day * 0.75:
            continue

        schedule.append({
            "time_slot": f"{_fmt(current_hour)} – {_fmt(end_hr)}",
            "activity": f"{act['name']} in {destination}",
            "duration_hrs": act["duration_hrs"],
            "estimated_cost": cost,
        })
        total_cost += cost
        current_hour = end_hr

        # Small gap between activities
        current_hour += 0.5

    # Add lunch if there's a gap around noon
    lunch_cost = round(budget_per_day * 0.10, 2)
    schedule.append({
        "time_slot": "13:00 – 14:00",
        "activity": f"Lunch — local restaurant in {destination}",
        "duration_hrs": 1.0,
        "estimated_cost": lunch_cost,
    })
    total_cost += lunch_cost

    # Add dinner
    dinner_cost = round(budget_per_day * 0.12, 2)
    schedule.append({
        "time_slot": "20:00 – 21:00",
        "activity": f"Dinner — recommended restaurant in {destination}",
        "duration_hrs": 1.0,
        "estimated_cost": dinner_cost,
    })
    total_cost += dinner_cost
    total_cost = round(total_cost, 2)

    # Sort schedule by time_slot for readability
    schedule.sort(key=lambda s: s["time_slot"])

    return {
        "destination": destination,
        "day_number": day_number,
        "activities": schedule,
        "total_estimated_cost": total_cost,
        "budget_per_day": budget_per_day,
        "within_budget": total_cost <= budget_per_day,
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fmt(hour: float) -> str:
    """Format a decimal hour (e.g. 9.5) as 'HH:MM'."""
    h = int(hour)
    m = int((hour - h) * 60)
    return f"{h:02d}:{m:02d}"
