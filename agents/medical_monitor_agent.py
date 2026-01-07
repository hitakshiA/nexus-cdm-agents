"""
NEXUS CDM Medical Monitor Agent
================================
Clinical safety specialist agent for SAE reconciliation,
safety signal detection, and pharmacovigilance oversight.

Implements ICH E2A/E6(R3) safety monitoring requirements.
"""

import sys


from agents.base_agent import BaseAgent, ToolDefinition
from agents.tools.safety_tools import SAFETY_TOOLS
from config import AGENT_SYSTEM_PROMPTS


class MedicalMonitorAgent(BaseAgent):
    """
    Medical Monitor Agent - Clinical Safety Specialist persona.

    Expertise:
    - SAE reconciliation and safety signal detection
    - Protocol deviation tracking and severity assessment
    - MedDRA/WHO-Drug coding review
    - Adverse event pattern analysis
    - Pharmacovigilance oversight

    Per ICH E2A and E6(R3), this agent ensures:
    - SAE reconciliation within 48 hours (regulatory requirement)
    - SUSAR reporting compliance
    - Safety signal detection and escalation
    - Medical coding completeness for submission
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
            for tool in SAFETY_TOOLS
        ]

        super().__init__(
            name="Medical Monitor Agent",
            system_prompt=AGENT_SYSTEM_PROMPTS['medical_monitor'],
            tools=tools,
            model=model
        )

    def check_sae_reconciliation(self, study_name: str = None) -> str:
        """Check SAE reconciliation status"""
        if study_name:
            return self.chat(
                f"Check the SAE reconciliation status for {study_name}. "
                f"Identify any pending reconciliations that violate the 48-hour "
                f"regulatory requirement. Prioritize by patient safety impact."
            )
        else:
            return self.chat(
                "Check SAE reconciliation status across all studies. "
                "Flag any critical reconciliation gaps that block database lock. "
                "Provide site-level detail for immediate follow-up."
            )

    def assess_safety_signals(self, study_name: str) -> str:
        """Assess potential safety signals"""
        return self.chat(
            f"Assess potential safety signals in {study_name}. "
            f"Look for site clustering of SAEs, severity imbalances, "
            f"and any patterns requiring medical review. "
            f"Reference ICH E2A for signal evaluation criteria."
        )

    def review_coding_status(self, study_name: str) -> str:
        """Review medical and drug coding completion"""
        return self.chat(
            f"Review MedDRA and WHO-Drug coding status for {study_name}. "
            f"Identify all uncoded terms that block regulatory submission. "
            f"Prioritize by term type and frequency."
        )

    def get_priority_safety_reviews(self) -> str:
        """Get prioritized list of safety items requiring review"""
        return self.chat(
            "Prioritize all safety items requiring medical monitor review "
            "across all studies. Use RBQM risk framework: "
            "Priority 1 = SAE reconciliation, Priority 2 = Coding, "
            "Priority 3 = Protocol deviations. Include specific actions needed."
        )

    def generate_safety_summary(self, study_name: str) -> str:
        """Generate comprehensive safety summary for a study"""
        return self.chat(
            f"Generate a comprehensive safety summary for {study_name} including: "
            f"1) SAE reconciliation status with any pending items "
            f"2) Safety signal assessment with site clustering analysis "
            f"3) Coding completion rates for MedDRA and WHO-Drug "
            f"4) Protocol deviation summary by severity "
            f"5) Recommended medical monitor actions"
        )


# Quick test function
def test_medical_monitor():
    """Test the Medical Monitor Agent"""
    agent = MedicalMonitorAgent()

    print("=" * 60)
    print("NEXUS CDM - Medical Monitor Agent Test")
    print("=" * 60)

    # Test query
    response = agent.chat(
        "What is the current SAE reconciliation status across all studies? "
        "Identify any critical safety items requiring immediate attention."
    )
    print("\nAgent Response:")
    print(response)

    return agent


if __name__ == "__main__":
    test_medical_monitor()
