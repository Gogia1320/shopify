"""
Budget Planner Agent
=====================
Uses the Gemini API with function-calling to estimate trip costs.
Registered tools: currency_converter, calculate_trip_budget.
"""

import json
import google.generativeai as genai

from tools.currency_converter import currency_converter
from tools.calculate_trip_budget import calculate_trip_budget


# ---------------------------------------------------------------------------
# Tool declarations for Gemini function-calling
# ---------------------------------------------------------------------------
_CURRENCY_CONVERTER_DECL = genai.protos.Tool(
    function_declarations=[
        genai.protos.FunctionDeclaration(
            name="currency_converter",
            description=(
                "Convert a monetary amount from one currency to another. "
                "Returns the converted amount and the exchange rate used."
            ),
            parameters=genai.protos.Schema(
                type=genai.protos.Type.OBJECT,
                properties={
                    "amount": genai.protos.Schema(
                        type=genai.protos.Type.NUMBER,
                        description="The monetary amount to convert.",
                    ),
                    "from_currency": genai.protos.Schema(
                        type=genai.protos.Type.STRING,
                        description="ISO-4217 source currency code (e.g. 'USD').",
                    ),
                    "to_currency": genai.protos.Schema(
                        type=genai.protos.Type.STRING,
                        description="ISO-4217 target currency code (e.g. 'EUR').",
                    ),
                },
                required=["amount", "from_currency", "to_currency"],
            ),
        )
    ]
)

_BUDGET_CALCULATOR_DECL = genai.protos.Tool(
    function_declarations=[
        genai.protos.FunctionDeclaration(
            name="calculate_trip_budget",
            description=(
                "Estimate the total trip budget broken down by accommodation, "
                "food, transport, and activities for a destination and travel style."
            ),
            parameters=genai.protos.Schema(
                type=genai.protos.Type.OBJECT,
                properties={
                    "destination": genai.protos.Schema(
                        type=genai.protos.Type.STRING,
                        description="Travel destination name (e.g. 'Paris').",
                    ),
                    "num_days": genai.protos.Schema(
                        type=genai.protos.Type.INTEGER,
                        description="Number of trip days (>= 1).",
                    ),
                    "travel_style": genai.protos.Schema(
                        type=genai.protos.Type.STRING,
                        description="One of 'budget', 'mid_range', or 'luxury'.",
                    ),
                },
                required=["destination", "num_days", "travel_style"],
            ),
        )
    ]
)

# Map function names → implementations
_TOOL_DISPATCH: dict = {
    "currency_converter": currency_converter,
    "calculate_trip_budget": calculate_trip_budget,
}


class BudgetPlannerAgent:
    """Agent that estimates and tracks trip costs via Gemini function-calling.

    Attributes:
        name:         Human-readable agent name.
        model:        Gemini model identifier to use.
        instructions: System-level instructions.
        tools:        Gemini Tool declarations for function calling.
    """

    def __init__(self, model: str = "gemini-2.0-flash") -> None:
        self.name = "BudgetPlannerAgent"
        self.model = model
        self.instructions = (
            "You are a meticulous travel budget planner. "
            "Use the provided tools to:\n"
            "1. Calculate the estimated trip budget using calculate_trip_budget\n"
            "2. Convert currencies if the user's budget is not in USD using currency_converter\n"
            "3. Provide a clear breakdown of costs by category\n"
            "4. Compare the estimated cost to the user's budget\n"
            "5. Suggest budget optimization tips if costs exceed the budget\n\n"
            "Always present numbers clearly and provide actionable advice."
        )
        self.tools = [_CURRENCY_CONVERTER_DECL, _BUDGET_CALCULATOR_DECL]

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def run(
        self,
        destination: str,
        num_days: int,
        travel_style: str,
        budget: float,
        currency: str,
    ) -> str:
        """Plan the budget for a trip and return a formatted report.

        Args:
            destination:  Travel destination.
            num_days:     Duration of trip in days.
            travel_style: "budget", "mid_range", or "luxury".
            budget:       User's total budget.
            currency:     Currency code for the user's budget (e.g. "USD").

        Returns:
            A string containing the budget analysis report.
        """
        model = genai.GenerativeModel(
            model_name=self.model,
            system_instruction=self.instructions,
            tools=self.tools,
        )
        chat = model.start_chat()

        prompt = (
            f"Plan the budget for a {num_days}-day trip to {destination}.\n"
            f"Travel style: {travel_style}\n"
            f"User's total budget: {budget} {currency}\n\n"
            f"Steps:\n"
            f"1. Use calculate_trip_budget to estimate costs in USD\n"
            f"2. If the currency is not USD, convert the user's budget to USD "
            f"using currency_converter for comparison\n"
            f"3. Provide a detailed breakdown and comparison\n"
            f"4. Suggest adjustments if over budget"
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
                break  # No more tool calls — model has produced its final answer

            # Execute each requested function call
            function_responses = []
            for fc in function_calls:
                fn = _TOOL_DISPATCH.get(fc.name)
                if fn is None:
                    result = {"error": f"Unknown function: {fc.name}"}
                else:
                    try:
                        result = fn(**dict(fc.args))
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

            # Send tool results back to the model
            response = await chat.send_message_async(function_responses)

        return response.text
