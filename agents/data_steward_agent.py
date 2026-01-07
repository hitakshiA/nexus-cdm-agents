"""
NEXUS CDM Data Steward Agent
============================
Expert Clinical Data Manager agent for query management,
data cleaning, and CRF completion tracking.

Implements ICH E6(R3) ALCOA principles for data integrity.
"""

import sys


from agents.base_agent import BaseAgent, ToolDefinition
from agents.tools.data_tools import DATA_TOOLS
from config import AGENT_SYSTEM_PROMPTS


class DataStewardAgent(BaseAgent):
    """
    Data Steward Agent - Clinical Data Manager persona.

    Expertise:
    - Query management and aging analysis (target: <3.2 days resolution)
    - Missing page and CRF completion tracking
    - Data entry error detection and cleaning recommendations
    - CDISC/SDTM compliance verification
    - ALCOA+ principles (Attributable, Legible, Contemporaneous, Original, Accurate)

    Per RBQM framework, this agent focuses on:
    - KRI: Query resolution rate, data entry error rate
    - QTL: 15-day warning, 30-day critical thresholds
    """

    def __init__(self, model: str = None):
        # Convert tool definitions to ToolDefinition objects
        tools = [
            ToolDefinition(
                name=tool['name'],
                description=tool['description'],
                parameters=tool['parameters'],
                function=tool['function']
            )
            for tool in DATA_TOOLS
        ]

        super().__init__(
            name="Data Steward Agent",
            system_prompt=AGENT_SYSTEM_PROMPTS['data_steward'],
            tools=tools,
            model=model
        )

    def analyze_study_queries(self, study_name: str) -> str:
        """Analyze query status for a specific study"""
        return self.chat(
            f"Analyze the query status for {study_name}. Focus on aging queries "
            f"exceeding RBQM thresholds (15-day warning, 30-day critical). "
            f"Identify worst-performing sites and recommend corrective actions."
        )

    def get_data_quality_assessment(self, study_name: str) -> str:
        """Get comprehensive data quality assessment"""
        return self.chat(
            f"Provide a comprehensive data quality assessment for {study_name}. "
            f"Calculate DQI scores for all sites, identify high-risk sites, "
            f"and prioritize remediation actions per RBQM framework."
        )

    def identify_missing_data(self, study_name: str) -> str:
        """Identify missing CRF pages and data gaps"""
        return self.chat(
            f"Identify all missing CRF pages for {study_name}. "
            f"Organize by site and visit type. Flag any sites exceeding "
            f"the 2% QTL threshold for missing data."
        )

    def get_high_priority_items(self) -> str:
        """Get high priority data management items across all studies"""
        return self.chat(
            "Identify high-priority data management items across all studies. "
            "Focus on sites with DQI below 85 (warning threshold). "
            "Provide actionable recommendations for each high-risk site."
        )


# Quick test function
def test_data_steward():
    """Test the Data Steward Agent"""
    agent = DataStewardAgent()

    print("=" * 60)
    print("NEXUS CDM - Data Steward Agent Test")
    print("=" * 60)

    # Test query
    response = agent.chat(
        "Give me an overview of all studies with their key data quality metrics."
    )
    print("\nAgent Response:")
    print(response)

    return agent


if __name__ == "__main__":
    test_data_steward()
