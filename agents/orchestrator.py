"""
NEXUS CDM Orchestrator Agent
============================
Central coordinator for multi-agent clinical trial data analysis.

Routes user queries to appropriate specialist agents and synthesizes
responses for actionable, stakeholder-appropriate insights.
"""

import json
import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from openai import OpenAI
import sys

from config import OPENAI_API_KEY, OPENAI_MODEL, AGENT_SYSTEM_PROMPTS

from agents.data_steward_agent import DataStewardAgent
from agents.medical_monitor_agent import MedicalMonitorAgent
from agents.regulatory_agent import RegulatoryAgent


@dataclass
class AgentResponse:
    """Response from a specialist agent"""
    agent_name: str
    response: str
    tools_used: List[str] = None


class OrchestratorAgent:
    """
    Orchestrator Agent - Central coordinator for NEXUS CDM.

    This agent:
    1. Interprets user queries about clinical trial data
    2. Routes requests to appropriate specialist agent(s)
    3. Synthesizes responses from multiple agents
    4. Ensures outputs are actionable and stakeholder-appropriate

    Specialist agents:
    - Data Steward Agent: Query management, data cleaning, CRF completion
    - Medical Monitor Agent: Safety data, SAE reconciliation, protocol deviations
    - Regulatory Agent: Submission readiness, audit preparation, compliance
    """

    def __init__(self, model: str = OPENAI_MODEL):
        self.model = model
        self.client = OpenAI(api_key=OPENAI_API_KEY)
        self.system_prompt = AGENT_SYSTEM_PROMPTS['orchestrator']

        # Initialize specialist agents
        self.data_steward = DataStewardAgent(model=model)
        self.medical_monitor = MedicalMonitorAgent(model=model)
        self.regulatory = RegulatoryAgent(model=model)

        self.conversation_history = []

        # Routing keywords for each agent
        self.routing_keywords = {
            'data_steward': [
                'query', 'queries', 'aging', 'missing page', 'crf', 'data quality',
                'dqi', 'data entry', 'error', 'cleaning', 'site performance',
                'completeness', 'non-conformant', 'alcoa'
            ],
            'medical_monitor': [
                'sae', 'safety', 'adverse event', 'ae', 'reconciliation',
                'medra', 'meddra', 'who-drug', 'whodd', 'coding', 'protocol deviation',
                'pharmacovigilance', 'signal', 'susar', 'serious'
            ],
            'regulatory': [
                'database lock', 'db lock', 'submission', 'audit', 'compliance',
                'cdisc', 'sdtm', 'fda', 'ema', 'ich', 'regulatory', 'readiness',
                'executive', 'summary', 'report', 'timeline', 'risk'
            ]
        }

    def _determine_agents(self, query: str) -> List[str]:
        """Determine which agent(s) should handle the query"""
        query_lower = query.lower()
        agents_needed = set()

        # Check keywords for routing
        for agent, keywords in self.routing_keywords.items():
            for keyword in keywords:
                if keyword in query_lower:
                    agents_needed.add(agent)

        # If no specific agent identified, use all for comprehensive response
        if not agents_needed:
            # Check for general queries
            if any(word in query_lower for word in ['overview', 'all', 'summary', 'status', 'everything']):
                agents_needed = {'data_steward', 'medical_monitor', 'regulatory'}
            else:
                # Default to data steward for general data questions
                agents_needed.add('data_steward')

        return list(agents_needed)

    def _route_to_agent(self, agent_name: str, query: str) -> AgentResponse:
        """Route query to specific agent"""
        if agent_name == 'data_steward':
            response = self.data_steward.chat(query)
            return AgentResponse(
                agent_name="Data Steward Agent",
                response=response,
                tools_used=list(self.data_steward._tool_functions.keys())
            )
        elif agent_name == 'medical_monitor':
            response = self.medical_monitor.chat(query)
            return AgentResponse(
                agent_name="Medical Monitor Agent",
                response=response,
                tools_used=list(self.medical_monitor._tool_functions.keys())
            )
        elif agent_name == 'regulatory':
            response = self.regulatory.chat(query)
            return AgentResponse(
                agent_name="Regulatory Agent",
                response=response,
                tools_used=list(self.regulatory._tool_functions.keys())
            )
        else:
            return AgentResponse(
                agent_name="Unknown",
                response="Agent not found",
                tools_used=[]
            )

    def _synthesize_responses(self, query: str, responses: List[AgentResponse]) -> str:
        """Synthesize multiple agent responses into coherent output"""
        if len(responses) == 1:
            return responses[0].response

        # For multiple agents, use GPT to synthesize
        synthesis_prompt = f"""
You are synthesizing responses from multiple specialist agents for the NEXUS CDM system.

Original query: {query}

Responses from specialist agents:
"""
        for resp in responses:
            synthesis_prompt += f"\n--- {resp.agent_name} ---\n{resp.response}\n"

        synthesis_prompt += """
Synthesize these responses into a single, coherent response that:
1. Addresses the user's original query comprehensively
2. Highlights critical items first (safety > compliance > data quality)
3. Provides specific, actionable recommendations
4. Uses proper clinical trial terminology (RBQM, KRI, QTL, ALCOA, etc.)
5. References specific sites, patients, or studies when available

Format the response clearly with sections if multiple topics are covered.
"""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": synthesis_prompt}
            ]
        )

        return response.choices[0].message.content

    def chat(self, query: str) -> str:
        """
        Process a user query through the multi-agent system.

        Args:
            query: User's natural language query

        Returns:
            Synthesized response from relevant specialist agents
        """
        # Store in history
        self.conversation_history.append({"role": "user", "content": query})

        # Determine which agents to use
        agents_needed = self._determine_agents(query)

        # Route to agents and collect responses
        responses = []
        for agent_name in agents_needed:
            response = self._route_to_agent(agent_name, query)
            responses.append(response)

        # Synthesize if multiple agents, otherwise return single response
        final_response = self._synthesize_responses(query, responses)

        # Store in history
        self.conversation_history.append({"role": "assistant", "content": final_response})

        return final_response

    def get_agent_info(self) -> Dict:
        """Get information about available agents and their capabilities"""
        return {
            "orchestrator": {
                "name": "NEXUS CDM Orchestrator",
                "role": "Central coordinator for clinical trial data analysis",
                "capabilities": ["Query routing", "Response synthesis", "Multi-agent coordination"]
            },
            "specialists": [
                {
                    "name": "Data Steward Agent",
                    "expertise": "Query management, data cleaning, CRF completion",
                    "tools": self.data_steward.get_tools_info()
                },
                {
                    "name": "Medical Monitor Agent",
                    "expertise": "Safety data, SAE reconciliation, protocol deviations",
                    "tools": self.medical_monitor.get_tools_info()
                },
                {
                    "name": "Regulatory Agent",
                    "expertise": "Submission readiness, audit preparation, compliance",
                    "tools": self.regulatory.get_tools_info()
                }
            ]
        }

    def reset_conversation(self):
        """Reset conversation history for all agents"""
        self.conversation_history = []
        self.data_steward.reset_conversation()
        self.medical_monitor.reset_conversation()
        self.regulatory.reset_conversation()

    # Convenience methods for common use cases
    def get_portfolio_overview(self) -> str:
        """Get overview of all studies"""
        return self.chat(
            "Provide a comprehensive overview of all studies including: "
            "patient/site counts, data quality metrics, safety status, "
            "and regulatory readiness. Highlight any critical issues."
        )

    def analyze_study(self, study_name: str) -> str:
        """Deep dive analysis of a specific study"""
        return self.chat(
            f"Provide a comprehensive analysis of {study_name} including: "
            f"1) Data quality assessment with DQI scores for all sites "
            f"2) Query aging report with RBQM thresholds "
            f"3) SAE reconciliation status "
            f"4) Database lock readiness assessment "
            f"Prioritize findings by patient safety impact."
        )

    def get_action_items(self) -> str:
        """Get prioritized action items across all studies"""
        return self.chat(
            "Generate a prioritized action item list across all studies. "
            "Categorize by: CRITICAL (safety/regulatory blockers), "
            "HIGH (data quality issues), MEDIUM (process improvements). "
            "Include specific sites/patients and responsible parties."
        )

    def assess_db_lock(self, study_name: str) -> str:
        """Assess database lock readiness for a study"""
        return self.chat(
            f"Assess database lock readiness for {study_name}. "
            f"Evaluate all criteria per FDA 21 CFR 312.62 and ICH E6(R3). "
            f"Provide GO/NO-GO recommendation with specific blockers if any."
        )


# Quick test function
def test_orchestrator():
    """Test the Orchestrator Agent"""
    print("=" * 70)
    print("NEXUS CDM - Orchestrator Agent Test")
    print("Neural EXpert Unified System for Clinical Data Management")
    print("=" * 70)

    orchestrator = OrchestratorAgent()

    # Print agent info
    info = orchestrator.get_agent_info()
    print("\nAvailable Agents:")
    print(f"  Orchestrator: {info['orchestrator']['name']}")
    for specialist in info['specialists']:
        print(f"  - {specialist['name']}: {specialist['expertise']}")

    print("\n" + "-" * 70)
    print("Test Query: Which sites need immediate attention across all studies?")
    print("-" * 70)

    response = orchestrator.chat(
        "Which sites need immediate attention across all studies? "
        "Consider data quality issues, safety concerns, and regulatory blockers."
    )

    print("\nOrchestrator Response:")
    print(response)

    return orchestrator


if __name__ == "__main__":
    test_orchestrator()
