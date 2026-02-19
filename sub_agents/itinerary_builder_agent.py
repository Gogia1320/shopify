"""
Itinerary Builder Agent
========================
Uses the Gemini API with function-calling to build a complete day-by-day
travel itinerary. Accepts budget constraints and research context to
produce a refined, actionable plan.
"""

import json
import google.generativeai as genai

from tools.generate_day_plan import generate_day_plan


# ---------------------------------------------------------------------------
# Tool declaration for Gemini function-calling
# ---------------------------------------------------------------------------
_DAY_PLAN_DECL = genai.protos.Tool(
    function_declarations=[
        genai.protos.FunctionDeclaration(
            name="generate_day_plan",
            description=(
                "Generate a structured single-day itinerary with time slots "
                "and estimated costs. Call once per day of the trip."
            ),
            parameters=genai.protos.Schema(
                type=genai.protos.Type.OBJECT,
                properties={
                    "destination": genai.protos.Schema(
                        type=genai.protos.Type.STRING,
                        description="Travel destination name.",
                    ),
                    "day_number": genai.protos.Schema(
                        type=genai.protos.Type.INTEGER,
                        description="Day number of the trip (1-indexed).",
                    ),
                    "interests": genai.protos.Schema(
                        type=genai.protos.Type.ARRAY,
                        items=genai.protos.Schema(type=genai.protos.Type.STRING),
                        description="List of interest categories (e.g. 'museums', 'food').",
                    ),
                    "budget_per_day": genai.protos.Schema(
                        type=genai.protos.Type.NUMBER,
                        description="Maximum daily spend in USD.",
                    ),
                },
                required=["destination", "day_number", "interests", "budget_per_day"],
            ),
        )
    ]
)

_TOOL_DISPATCH: dict = {
    "generate_day_plan": generate_day_plan,
}


class ItineraryBuilderAgent:
    """Agent that assembles a full multi-day itinerary using Gemini + tools.

    Attributes:
        name:         Human-readable agent name.
        model:        Gemini model identifier to use.
        instructions: System-level instructions.
        tools:        Gemini Tool declarations for function calling.
    """

    def __init__(self, model: str = "gemini-2.0-flash") -> None:
        self.name = "ItineraryBuilderAgent"
        self.model = model
        self.instructions = (
            "You are an expert travel itinerary builder. Your job is to create "
            "a detailed, day-by-day travel plan.\n\n"
            "Rules:\n"
            "1. Use the generate_day_plan tool for EACH day of the trip\n"
            "2. Consider the destination research provided for attraction ideas\n"
            "3. Stay within the daily budget provided by the budget planner\n"
            "4. Ensure variety — don't repeat the same activities\n"
            "5. Include practical details like meal times and transport\n"
            "6. Format the final itinerary beautifully with clear day headers\n\n"
            "After generating all day plans, compile them into a comprehensive "
            "itinerary with a summary of total costs."
        )
        self.tools = [_DAY_PLAN_DECL]

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def run(
        self,
        destination: str,
        num_days: int,
        interests: list[str],
        budget_per_day: float,
        research_report: str,
        budget_report: str,
    ) -> str:
        """Build a complete itinerary and return a formatted plan.

        Args:
            destination:      Travel destination.
            num_days:         Number of days.
            interests:        User's interest categories.
            budget_per_day:   Daily budget in USD.
            research_report:  Output from DestinationResearchAgent.
            budget_report:    Output from BudgetPlannerAgent.

        Returns:
            A string containing the full day-by-day itinerary.
        """
        model = genai.GenerativeModel(
            model_name=self.model,
            system_instruction=self.instructions,
            tools=self.tools,
        )
        chat = model.start_chat()

        prompt = (
            f"Build a {num_days}-day itinerary for {destination}.\n\n"
            f"== Destination Research ==\n{research_report}\n\n"
            f"== Budget Analysis ==\n{budget_report}\n\n"
            f"Traveller's interests: {', '.join(interests)}\n"
            f"Daily budget: ${budget_per_day:.2f} USD\n\n"
            f"Please use the generate_day_plan tool for each day (day 1 through "
            f"day {num_days}) and then compile the results into a beautiful, "
            f"comprehensive itinerary. Include a total cost summary at the end."
        )

        response = await chat.send_message_async(prompt)

        # --- Handle function-calling loop --------------------------------
        while response.candidates[0].content.parts:
            function_calls = [
                part.function_call
                for part in response.candidates[0].content.parts
                if part.function_call.name
            ]
            if not function_calls:
                break

            function_responses = []
            for fc in function_calls:
                fn = _TOOL_DISPATCH.get(fc.name)
                if fn is None:
                    result = {"error": f"Unknown function: {fc.name}"}
                else:
                    try:
                        # Convert proto args → Python dict
                        args = dict(fc.args)
                        # Handle 'interests' — may arrive as a RepeatedComposite
                        if "interests" in args:
                            args["interests"] = list(args["interests"])
                        result = fn(**args)
                    except Exception as exc:
                        result = {"error": str(exc)}

                function_responses.append(
                    genai.protos.Part(
                        function_response=genai.protos.FunctionResponse(
                            name=fc.name,
                            response={"result": json.dumps(result)},
                        )
                    )
                )

            response = await chat.send_message_async(function_responses)

        return response.text
