"""
Destination Research Agent
===========================
Uses the Gemini API to research travel destinations — attractions,
visa requirements, best time to visit, local tips, and safety info.
"""

import google.generativeai as genai


class DestinationResearchAgent:
    """Agent that researches a destination and returns structured travel info.

    Attributes:
        name:         Human-readable agent name.
        model:        Gemini model identifier to use.
        instructions: System-level instructions that shape the agent's behaviour.
        tools:        List of tool configurations (empty — uses prompt-only approach).
    """

    def __init__(self, model: str = "gemini-2.0-flash") -> None:
        self.name = "DestinationResearchAgent"
        self.model = model
        self.instructions = (
            "You are a world-class travel research assistant. "
            "Given a destination, provide comprehensive travel research including:\n"
            "1. Top attractions and must-see places\n"
            "2. Visa requirements for common nationalities\n"
            "3. Best time to visit (weather, seasons, festivals)\n"
            "4. Local tips (transport, etiquette, useful phrases)\n"
            "5. Safety considerations\n"
            "6. Recommended areas to stay\n\n"
            "Format your response clearly with headers for each section. "
            "Be specific and actionable."
        )
        self.tools: list = []  # Uses prompt-only Gemini research

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def run(self, destination: str, num_days: int) -> str:
        """Research *destination* and return a formatted research report.

        Args:
            destination: The travel destination to research.
            num_days:    Trip duration — helps tailor recommendations.

        Returns:
            A string containing the full research report.
        """
        model = genai.GenerativeModel(
            model_name=self.model,
            system_instruction=self.instructions,
        )

        prompt = (
            f"Research the travel destination: {destination}\n"
            f"Trip duration: {num_days} days\n\n"
            f"Provide a comprehensive travel research report covering "
            f"attractions, visa requirements, best time to visit, local tips, "
            f"safety info, and recommended areas to stay.\n"
            f"Make it practical and specific to a {num_days}-day trip."
        )

        response = await model.generate_content_async(prompt)
        return response.text
