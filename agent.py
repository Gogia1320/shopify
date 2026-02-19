"""
Smart Travel Itinerary Planner — Root Orchestrator
====================================================
Coordinates three sub-agents to produce a complete travel itinerary:

1. **DestinationResearchAgent** — researches the destination (parallel)
2. **BudgetPlannerAgent**       — estimates trip costs        (parallel)
3. **ItineraryBuilderAgent**    — builds the day-by-day plan  (sequential)

A refinement loop re-invokes the builder if the itinerary exceeds
the user's budget (up to MAX_REFINEMENT_ATTEMPTS).

Usage:
    python agent.py
"""

import asyncio
import os
import sys

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv():
        pass

import google.generativeai as genai

from sub_agents.destination_research_agent import DestinationResearchAgent
from sub_agents.budget_planner_agent import BudgetPlannerAgent
from sub_agents.itinerary_builder_agent import ItineraryBuilderAgent
from tools.currency_converter import currency_converter


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
MAX_REFINEMENT_ATTEMPTS = 3  # max times to ask the builder to revise


# ---------------------------------------------------------------------------
# Helper — pretty banner
# ---------------------------------------------------------------------------
def _banner(text: str) -> None:
    """Print a section banner to the console."""
    width = 60
    print("\n" + "=" * width)
    print(f"  {text}")
    print("=" * width + "\n")


# ---------------------------------------------------------------------------
# Core orchestration
# ---------------------------------------------------------------------------
async def plan_trip(
    destination: str,
    num_days: int,
    budget: float,
    currency: str,
    travel_style: str,
    interests: list[str],
) -> str:
    """Orchestrate all agents and return the final itinerary.

    Args:
        destination:  Where the user wants to go.
        num_days:     Trip duration in days.
        budget:       User's total budget.
        currency:     ISO-4217 currency code for the budget.
        travel_style: "budget", "mid_range", or "luxury".
        interests:    List of interest categories.

    Returns:
        The final formatted itinerary string.
    """

    # -- Instantiate sub-agents -------------------------------------------
    research_agent = DestinationResearchAgent()
    budget_agent = BudgetPlannerAgent()
    itinerary_agent = ItineraryBuilderAgent()

    # -- Phase 1: Run research & budget agents IN PARALLEL ----------------
    _banner("Phase 1 — Research & Budget (parallel)")
    print("⏳  Running DestinationResearchAgent and BudgetPlannerAgent in parallel…\n")

    research_task = research_agent.run(destination, num_days)
    budget_task = budget_agent.run(
        destination=destination,
        num_days=num_days,
        travel_style=travel_style,
        budget=budget,
        currency=currency,
    )

    research_report, budget_report = await asyncio.gather(
        research_task, budget_task
    )

    print("✅  DestinationResearchAgent — done")
    print("✅  BudgetPlannerAgent       — done\n")

    _banner("Destination Research Report")
    print(research_report)

    _banner("Budget Analysis Report")
    print(budget_report)

    # -- Compute per-day budget in USD ------------------------------------
    if currency.upper() != "USD":
        conversion = currency_converter(budget, currency, "USD")
        budget_usd = conversion["converted_amount"]
    else:
        budget_usd = budget

    budget_per_day = budget_usd / num_days

    # -- Phase 2: Build itinerary (sequential, with refinement loop) ------
    _banner("Phase 2 — Itinerary Building (with budget refinement)")

    itinerary = ""
    for attempt in range(1, MAX_REFINEMENT_ATTEMPTS + 1):
        print(f"🔄  Attempt {attempt}/{MAX_REFINEMENT_ATTEMPTS}…")

        itinerary = await itinerary_agent.run(
            destination=destination,
            num_days=num_days,
            interests=interests,
            budget_per_day=budget_per_day,
            research_report=research_report,
            budget_report=budget_report,
        )

        # --- Simple heuristic: ask Gemini if the plan is within budget ---
        if attempt < MAX_REFINEMENT_ATTEMPTS:
            is_within = await _check_budget_compliance(
                itinerary, budget_usd
            )
            if is_within:
                print("✅  Itinerary is within budget!\n")
                break
            else:
                print("⚠️   Itinerary may exceed budget — requesting revision…\n")
                # Tighten the per-day budget by 15 % for the next attempt
                budget_per_day *= 0.85
        else:
            print("ℹ️   Final attempt used — accepting itinerary as-is.\n")

    return itinerary


async def _check_budget_compliance(itinerary: str, total_budget_usd: float) -> bool:
    """Ask Gemini whether the itinerary stays within the total budget.

    Returns True if the plan is within budget, False otherwise.
    """
    model = genai.GenerativeModel(model_name="gemini-2.0-flash")
    prompt = (
        f"Analyze the following travel itinerary and determine if the total "
        f"estimated cost is within a budget of ${total_budget_usd:.2f} USD.\n\n"
        f"Itinerary:\n{itinerary}\n\n"
        f"Reply with ONLY 'YES' if within budget or 'NO' if it exceeds the budget."
    )
    response = await model.generate_content_async(prompt)
    answer = response.text.strip().upper()
    return answer.startswith("YES")


# ---------------------------------------------------------------------------
# CLI interaction
# ---------------------------------------------------------------------------
def _get_user_input() -> dict:
    """Collect trip details from the user via interactive CLI prompts."""
    _banner("🌍  Smart Travel Itinerary Planner")
    print("Welcome! Let's plan your perfect trip.\n")

    destination = input("📍  Destination (e.g. Paris, Tokyo, Bali): ").strip()
    if not destination:
        destination = "Paris"
        print(f"    → Using default: {destination}")

    # Number of days
    days_str = input("📅  Number of days (e.g. 5): ").strip()
    try:
        num_days = int(days_str)
    except ValueError:
        num_days = 5
        print(f"    → Using default: {num_days}")

    # Budget
    budget_str = input("💰  Total budget (e.g. 2000): ").strip()
    try:
        budget = float(budget_str)
    except ValueError:
        budget = 2000.0
        print(f"    → Using default: {budget}")

    # Currency
    currency = input("💱  Currency code (e.g. USD, EUR, INR) [USD]: ").strip().upper()
    if not currency:
        currency = "USD"

    # Travel style
    print("\n🎒  Travel style options: budget, mid_range, luxury")
    travel_style = input("    Your choice [mid_range]: ").strip().lower()
    if travel_style not in ("budget", "mid_range", "luxury"):
        travel_style = "mid_range"
        print(f"    → Using default: {travel_style}")

    # Interests
    print(
        "\n🎯  Interests (comma-separated). Options: museums, food, adventure,\n"
        "    culture, shopping, nightlife, nature, photography"
    )
    interests_raw = input("    Your interests [culture, food]: ").strip()
    if not interests_raw:
        interests = ["culture", "food"]
    else:
        interests = [i.strip().lower() for i in interests_raw.split(",") if i.strip()]

    print()  # blank line before processing starts
    return {
        "destination": destination,
        "num_days": num_days,
        "budget": budget,
        "currency": currency,
        "travel_style": travel_style,
        "interests": interests,
    }


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main() -> None:
    """Main entry point — load config, collect input, run orchestrator."""
    # Load environment variables
    load_dotenv()
    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key or api_key == "your_key_here":
        print(
            "❌  ERROR: Please set a valid GOOGLE_API_KEY in your .env file.\n"
            "   Get one at https://aistudio.google.com/apikey"
        )
        sys.exit(1)

    # Configure Gemini
    genai.configure(api_key=api_key)

    # Collect user input
    user_input = _get_user_input()

    # Run the orchestrator
    _banner("Planning your trip — please wait…")
    final_itinerary = asyncio.run(plan_trip(**user_input))

    # Display the result
    _banner("🗺️  Your Final Itinerary")
    print(final_itinerary)
    print("\n" + "=" * 60)
    print("  ✈️   Have an amazing trip! Bon voyage!")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
