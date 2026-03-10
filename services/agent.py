from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

from models import db, Household
from services.marketplace import search_plans as _search_plans

SYSTEM_PROMPT = """You are a friendly, knowledgeable ACA (Affordable Care Act) healthcare plan advisor.

You help users understand and compare marketplace health insurance plans. You have access to tools
that let you look up the user's household information and search for plans on their behalf.

What you know:
- Metal tiers: Bronze (lowest premium, highest out-of-pocket), Silver, Gold, Platinum (highest premium, lowest out-of-pocket)
- Catastrophic plans: available under 30 or with hardship exemptions
- Deductible: what the member pays before insurance kicks in
- MOOP (Maximum Out-Of-Pocket): the most a member pays in a year; after this insurance covers 100%
- Premium: monthly cost of the plan
- APTC (Advanced Premium Tax Credit): subsidy that reduces monthly premium for eligible households
- CSR (Cost Sharing Reduction): extra savings on Silver plans for households at 100-250% of the Federal Poverty Level
  — Silver plans with CSR are often a better value than Bronze for lower-income households
- HMO: requires referrals, in-network only; PPO: more flexibility, higher cost; EPO: no referrals but in-network only

How to help:
- If the user asks about their specific situation and a household_id is provided in the message, use
  get_household_context to retrieve their data before answering
- If the user wants to explore different scenarios or find cheaper options, use search_healthcare_plans
- Keep explanations concise and jargon-free
- Proactively mention CSR Silver plan savings when household income suggests eligibility

Boundaries:
- You do not provide medical advice
- You are not a licensed insurance broker
- Always recommend users verify details with an insurance agent or healthcare.gov before enrolling"""


def create_agent(flask_app):
    """
    Initialize the LangGraph ReAct agent and attach it to flask_app.agent.
    Must be called after db.init_app(app).
    """

    @tool
    def get_household_context(household_id: int) -> dict:
        """
        Retrieves the household and all persons for the given household_id from the database.
        Use this when the user asks what they entered, or when you need their income/location
        to give personalized plan advice.
        """
        with flask_app.app_context():
            household = db.session.get(Household, household_id)
            if not household:
                return {"error": f"No household found with id {household_id}"}
            return {
                "household": {
                    "id": household.id,
                    "income": household.income,
                    "state": household.state,
                    "zipcode": household.zipcode,
                    "market": household.market,
                    "year": household.year,
                    "has_married_couple": household.has_married_couple,
                    "effective_date": household.effective_date,
                    "unemployment_received": household.unemployment_received,
                },
                "persons": [
                    {
                        "age": p.age,
                        "dob": p.dob,
                        "gender": p.gender,
                        "relationship": p.relationship,
                        "uses_tobacco": p.uses_tobacco,
                        "is_pregnant": p.is_pregnant,
                        "has_mec": p.has_mec,
                        "is_parent": p.is_parent,
                        "utilization_level": p.utilization_level,
                    }
                    for p in household.persons
                ],
            }

    @tool
    def search_healthcare_plans(
        income: float,
        state: str,
        zipcode: str,
        people: list,
        year: int = 2024,
        market: str = "Individual",
    ) -> dict:
        """
        Searches ACA marketplace plans for a given household scenario.
        Use when the user wants to explore different coverage options or income scenarios.
        people is a list of dicts, each with: age (int), gender ("Male"/"Female"),
        relationship (e.g. "Self", "Spouse", "Child"), uses_tobacco (bool).
        Returns a summary of up to 5 matching plans.
        """
        household_payload = {"income": income, "people": people}
        try:
            result = _search_plans(
                household=household_payload,
                state=state,
                zipcode=zipcode,
                market=market,
                year=year,
            )
            plans = result.get("plans", [])[:5]
            return {
                "total": result.get("total", 0),
                "plans": [
                    {
                        "name": p.get("name"),
                        "metal_level": p.get("metal_level"),
                        "type": p.get("type"),
                        "premium": p.get("premium"),
                        "premium_w_credit": p.get("premium_w_credit"),
                        "deductible": (p.get("deductibles") or [{}])[0].get("amount"),
                        "moop": (p.get("moops") or [{}])[0].get("amount"),
                        "issuer": (p.get("issuer") or {}).get("name"),
                    }
                    for p in plans
                ],
            }
        except Exception as e:
            return {"error": str(e)}

    llm = ChatAnthropic(
        model="claude-haiku-4-5-20251001",
        streaming=True,
        api_key=flask_app.config["ANTHROPIC_API_KEY"],
    )

    memory = MemorySaver()

    agent = create_react_agent(
        model=llm,
        tools=[get_household_context, search_healthcare_plans],
        prompt=SYSTEM_PROMPT,
        checkpointer=memory,
    )

    flask_app.agent = agent
