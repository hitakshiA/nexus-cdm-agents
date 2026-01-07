"""
NEXUS CDM Regulatory Agent
===========================
Submission and compliance specialist agent for database lock
readiness, audit preparation, and regulatory compliance.

Implements ICH E6(R3), FDA 21 CFR Part 11, and CDISC standards.
"""

import sys


from agents.base_agent import BaseAgent, ToolDefinition
from agents.tools.compliance_tools import COMPLIANCE_TOOLS
from config import AGENT_SYSTEM_PROMPTS


class RegulatoryAgent(BaseAgent):
    """
    Regulatory Agent - Submission and Compliance Specialist persona.

    Expertise:
    - Database lock readiness assessment
    - Audit/inspection preparation
    - ICH E6(R3) compliance verification
    - CDISC submission package requirements
    - 21 CFR Part 11 electronic records compliance

    This agent provides:
    - Go/No-Go recommendations with regulatory justification
    - Audit-ready documentation and checklists
    - Submission risk assessment and mitigation
    - Executive summaries for stakeholder communication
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
            for tool in COMPLIANCE_TOOLS
        ]

        super().__init__(
            name="Regulatory Agent",
            system_prompt=AGENT_SYSTEM_PROMPTS['regulatory'],
            tools=tools,
            model=model
        )

    def assess_db_lock_readiness(self, study_name: str) -> str:
        """Assess database lock readiness with recommendation"""
        return self.chat(
            f"Assess database lock readiness for {study_name}. "
            f"Evaluate all lock criteria per FDA 21 CFR 312.62 and ICH E6(R3). "
            f"Provide a GO/NO-GO recommendation with detailed justification "
            f"for any blockers or warnings identified."
        )

    def prepare_for_audit(self, study_name: str, audit_type: str = "regulatory") -> str:
        """Generate audit preparation materials"""
        return self.chat(
            f"Prepare audit materials for {study_name} for a {audit_type} audit. "
            f"Generate a comprehensive checklist per ICH E6(R3) requirements. "
            f"Identify any items requiring immediate attention before the audit."
        )

    def verify_submission_readiness(self, study_name: str) -> str:
        """Verify regulatory submission readiness"""
        return self.chat(
            f"Verify regulatory submission readiness for {study_name}. "
            f"Check CDISC/SDTM compliance, calculate submission risk score, "
            f"and identify any factors that may delay submission. "
            f"Provide specific mitigation recommendations."
        )

    def generate_executive_report(self, study_name: str = None) -> str:
        """Generate executive summary report"""
        if study_name:
            return self.chat(
                f"Generate an executive summary report for {study_name}. "
                f"Include key metrics (DQI, query resolution, SAE reconciliation), "
                f"overall status, key findings, and regulatory readiness assessment. "
                f"Format for clinical trial leadership audience."
            )
        else:
            return self.chat(
                "Generate an executive summary report across all studies. "
                "Provide portfolio-level metrics, identify studies requiring attention, "
                "and summarize overall regulatory readiness. "
                "Format for senior leadership/sponsor audience."
            )

    def get_submission_timeline_risk(self, study_name: str) -> str:
        """Assess risk to submission timeline"""
        return self.chat(
            f"Calculate submission timeline risk for {study_name}. "
            f"Analyze all risk factors (queries, SAE, coding, completeness, labs), "
            f"quantify potential delay impact, and recommend prioritized actions "
            f"to mitigate risks to the submission timeline."
        )


# Quick test function
def test_regulatory():
    """Test the Regulatory Agent"""
    agent = RegulatoryAgent()

    print("=" * 60)
    print("NEXUS CDM - Regulatory Agent Test")
    print("=" * 60)

    # Test query
    response = agent.chat(
        "Generate an executive summary for all studies showing overall "
        "regulatory readiness and any critical issues requiring attention."
    )
    print("\nAgent Response:")
    print(response)

    return agent


if __name__ == "__main__":
    test_regulatory()
