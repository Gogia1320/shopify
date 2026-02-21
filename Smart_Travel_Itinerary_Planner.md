# ✈️ Smart Travel Itinerary Planner (Multi-Agent System)

## 📌 Brief Description

Smart Travel Itinerary Planner is a Python-based multi-agent AI system that generates complete, budget-aware travel itineraries using Google Gemini API.

The system uses a modular **multi-agent architecture** where specialized agents collaborate to:

- Research travel destinations
- Estimate trip budgets
- Convert currencies
- Generate day-by-day itineraries
- Refine plans dynamically if they exceed the user's budget

The project demonstrates agent orchestration, tool integration, parallel execution, and refinement loops in a clean and scalable architecture.

---

## 🧠 Architecture Overview

### 🔹 Root Agent (Orchestrator)
- Runs DestinationResearchAgent and BudgetPlannerAgent in parallel
- Passes their outputs sequentially to ItineraryBuilderAgent
- Implements a refinement loop if the itinerary exceeds budget

### 🔹 Sub-Agents
- **DestinationResearchAgent** – Finds attractions, visa info, best time to visit, and travel tips  
- **BudgetPlannerAgent** – Estimates total trip cost and performs currency conversion  
- **ItineraryBuilderAgent** – Generates day-by-day structured itinerary within budget constraints  

### 🔹 Tools
- `currency_converter()`
- `calculate_trip_budget()`
- `generate_day_plan()`

---

## 📁 Project Structure
smart_travel_planner/
├── .env
├── .gitignore
├── requirements.txt
├── problem_statement.md
├── agent.py
├── sub_agents/
│ ├── destination_research_agent.py
│ ├── budget_planner_agent.py
│ └── itinerary_builder_agent.py
└── tools/
├── currency_converter.py
├── calculate_trip_budget.py
└── generate_day_plan.py


---

## ⚙️ Setup Instructions

### 1️⃣ Clone the Repository

    ```bash
    git clone <your-repository-url>
    cd smart_travel_planner
## Create Virtual Environment
     ```
     python -m venv .venv

## Install Dependencies

    pip install -r requirements.txt

## Configure Environment Variables
  Create a .env file in the root directory:
     
     GOOGLE_API_KEY=your_api_key_here

## How to Run the Agent
     python agent.py


