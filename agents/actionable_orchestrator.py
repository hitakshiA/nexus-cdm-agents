"""
NEXUS CDM Actionable Orchestrator
==================================
Enhanced orchestrator that can EXECUTE actions, not just answer questions.

This is what makes the system truly AGENTIC - it doesn't just provide insights,
it takes action on behalf of the user.
"""

import json
import re
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from openai import OpenAI
import sys


from config import OPENAI_API_KEY, OPENAI_MODEL, AGENT_SYSTEM_PROMPTS
from agents.tools.data_tools import get_data_loader, DATA_TOOLS
from agents.tools.safety_tools import get_safety_loader, SAFETY_TOOLS
from agents.tools.compliance_tools import COMPLIANCE_TOOLS
from core.alerting import get_alert_engine, AlertSeverity
from core.automation import get_automation_engine, TaskType
from core.roles import UserSession, UserRole


class ActionableOrchestrator:
    """
    Orchestrator that can both ANALYZE and ACT.

    Key difference from basic orchestrator:
    - Can execute automated tasks (generate queries, create reports)
    - Can acknowledge/resolve alerts
    - Can trigger workflows
    - Maintains context of what actions were taken
    """

    def __init__(self, user_session: Optional[UserSession] = None):
        self.client = OpenAI(api_key=OPENAI_API_KEY)
        self.model = OPENAI_MODEL
        self.user_session = user_session
        self.data_loader = get_data_loader()
        self.safety_loader = get_safety_loader()
        self.alert_engine = get_alert_engine()
        self.automation_engine = get_automation_engine()
        self.conversation_history = []
        self.actions_taken = []

        # Build action-aware system prompt
        self.system_prompt = self._build_system_prompt()

        # Define available actions
        self.available_actions = self._define_actions()

    def _build_system_prompt(self) -> str:
        """Build role-aware system prompt"""
        base_prompt = AGENT_SYSTEM_PROMPTS['orchestrator']

        action_prompt = """

You are an ACTIONABLE AI assistant. You don't just answer questions - you EXECUTE tasks.

When the user asks you to DO something (not just tell them about something), you should:
1. Understand the action they want
2. Execute the action using available tools
3. Report what you did and the results

Available Actions You Can Execute:
- Generate data queries for discrepancies
- Generate reports (CRA site report, CTT executive report, Site performance report)
- Acknowledge alerts
- Resolve alerts
- Create action items
- Schedule automated reminders
- Escalate issues

When you take an action, always confirm:
1. What action you took
2. What the result was
3. Any follow-up needed

If the user says "generate", "create", "make", "send", "resolve", "acknowledge" -
they want you to DO something, not just describe it.
"""

        role_prompt = ""
        if self.user_session:
            from core.roles import RoleConfiguration
            role_prompt = f"\n\nUser Role: {self.user_session.role.value}\n"
            role_prompt += RoleConfiguration.ROLE_AI_PROMPTS.get(self.user_session.role, "")

        return base_prompt + action_prompt + role_prompt

    def _define_actions(self) -> Dict:
        """Define executable actions"""
        return {
            "generate_query": {
                "description": "Generate a data query for a discrepancy",
                "parameters": ["study", "site_id", "patient_id", "field", "query_type"],
                "executor": self._execute_generate_query
            },
            "generate_report": {
                "description": "Generate a report",
                "parameters": ["report_type", "study", "site_id"],
                "executor": self._execute_generate_report
            },
            "acknowledge_alert": {
                "description": "Acknowledge an alert",
                "parameters": ["alert_id"],
                "executor": self._execute_acknowledge_alert
            },
            "resolve_alert": {
                "description": "Resolve an alert",
                "parameters": ["alert_id", "resolution_note"],
                "executor": self._execute_resolve_alert
            },
            "create_action_items": {
                "description": "Create prioritized action items for a site",
                "parameters": ["study", "site_id"],
                "executor": self._execute_create_action_items
            },
            "run_alert_scan": {
                "description": "Scan all data and generate new alerts",
                "parameters": [],
                "executor": self._execute_alert_scan
            },
            "auto_generate_queries": {
                "description": "Auto-generate queries for all discrepancies at a site",
                "parameters": ["study", "site_id"],
                "executor": self._execute_auto_generate_queries
            }
        }

    def _execute_generate_query(self, **kwargs) -> Dict:
        """Execute query generation"""
        task = self.automation_engine.create_task(
            task_type=TaskType.GENERATE_QUERY,
            study=kwargs.get('study', 'Unknown'),
            triggered_by="user_request",
            input_data={
                "query_type": kwargs.get('query_type', 'missing_data'),
                "field_name": kwargs.get('field', 'Unknown'),
                "visit": kwargs.get('visit', 'Unknown'),
                "context": kwargs
            },
            site_id=kwargs.get('site_id'),
            patient_id=kwargs.get('patient_id')
        )
        result = self.automation_engine.execute_task(task)
        self.actions_taken.append({
            "action": "generate_query",
            "task_id": task.id,
            "status": result.status.value,
            "timestamp": datetime.now().isoformat()
        })
        return result.output_data

    def _execute_generate_report(self, **kwargs) -> Dict:
        """Execute report generation"""
        report_type = kwargs.get('report_type', 'cra')
        study = kwargs.get('study', 'Study 1')
        site_id = kwargs.get('site_id')

        if report_type == 'cra' and site_id:
            study_data = self.data_loader.get_study_data(study)
            if study_data and site_id in study_data['sites']:
                site_data = study_data['sites'][site_id]
                metrics = {
                    'dqi': 85,  # Calculate actual
                    'patients': len(site_data['patients']),
                    'open_queries': site_data['open_queries'],
                    'missing_pages': site_data['missing_pages'],
                    'aging_queries': 0
                }
                report = self.automation_engine.report_generator.generate_cra_site_report(
                    study, site_id, site_data, metrics
                )
                self.actions_taken.append({
                    "action": "generate_report",
                    "report_type": "cra",
                    "study": study,
                    "site_id": site_id,
                    "timestamp": datetime.now().isoformat()
                })
                return report

        elif report_type == 'ctt':
            all_studies = self.data_loader.get_all_studies()
            alerts = self.alert_engine.get_alerts(unresolved_only=True)
            report = self.automation_engine.report_generator.generate_ctt_portfolio_report(
                all_studies, alerts
            )
            self.actions_taken.append({
                "action": "generate_report",
                "report_type": "ctt",
                "timestamp": datetime.now().isoformat()
            })
            return report

        return {"error": "Invalid report parameters"}

    def _execute_acknowledge_alert(self, **kwargs) -> Dict:
        """Acknowledge an alert"""
        alert_id = kwargs.get('alert_id')
        user = self.user_session.name if self.user_session else "System"

        success = self.alert_engine.acknowledge_alert(alert_id, user)
        self.actions_taken.append({
            "action": "acknowledge_alert",
            "alert_id": alert_id,
            "success": success,
            "timestamp": datetime.now().isoformat()
        })
        return {"acknowledged": success, "alert_id": alert_id, "by": user}

    def _execute_resolve_alert(self, **kwargs) -> Dict:
        """Resolve an alert"""
        alert_id = kwargs.get('alert_id')
        note = kwargs.get('resolution_note', '')

        success = self.alert_engine.resolve_alert(alert_id, note)
        self.actions_taken.append({
            "action": "resolve_alert",
            "alert_id": alert_id,
            "success": success,
            "timestamp": datetime.now().isoformat()
        })
        return {"resolved": success, "alert_id": alert_id}

    def _execute_create_action_items(self, **kwargs) -> Dict:
        """Create prioritized action items"""
        study = kwargs.get('study')
        site_id = kwargs.get('site_id')

        study_data = self.data_loader.get_study_data(study)
        if not study_data or site_id not in study_data['sites']:
            return {"error": "Study or site not found"}

        site_data = study_data['sites'][site_id]
        action_items = []

        # Priority 1: Aging queries
        aging_queries = [q for q in study_data['queries']
                        if q['site_id'] == site_id and q['status'] == 'Open' and q['days_open'] > 15]
        if aging_queries:
            action_items.append({
                "priority": 1,
                "category": "Query Resolution",
                "action": f"Resolve {len(aging_queries)} queries aging >15 days",
                "owner": "Site",
                "due": "Immediate",
                "details": [{"patient": q['patient_id'], "days": q['days_open']} for q in aging_queries[:5]]
            })

        # Priority 2: Missing pages
        if site_data['missing_pages'] > 5:
            action_items.append({
                "priority": 2,
                "category": "Data Entry",
                "action": f"Complete {site_data['missing_pages']} missing CRF pages",
                "owner": "Site",
                "due": "Within 1 week"
            })

        # Priority 3: Lab issues
        if site_data['lab_issues'] > 0:
            action_items.append({
                "priority": 3,
                "category": "Lab Data",
                "action": f"Review {site_data['lab_issues']} lab data issues",
                "owner": "Site/CRA",
                "due": "Within 2 weeks"
            })

        self.actions_taken.append({
            "action": "create_action_items",
            "study": study,
            "site_id": site_id,
            "items_created": len(action_items),
            "timestamp": datetime.now().isoformat()
        })

        return {
            "study": study,
            "site_id": site_id,
            "action_items": action_items,
            "generated_at": datetime.now().isoformat()
        }

    def _execute_alert_scan(self, **kwargs) -> Dict:
        """Run full alert scan"""
        new_alerts = self.alert_engine.run_full_scan(self.data_loader, self.safety_loader)
        self.actions_taken.append({
            "action": "alert_scan",
            "alerts_generated": len(new_alerts),
            "timestamp": datetime.now().isoformat()
        })
        return {
            "scan_completed": True,
            "new_alerts": len(new_alerts),
            "alert_summary": self.alert_engine.get_summary()
        }

    def _execute_auto_generate_queries(self, **kwargs) -> Dict:
        """Auto-generate queries for site discrepancies"""
        study = kwargs.get('study')
        site_id = kwargs.get('site_id')

        study_data = self.data_loader.get_study_data(study)
        if not study_data:
            return {"error": "Study not found"}

        # Find discrepancies for this site
        discrepancies = []
        for query in study_data['queries']:
            if query['site_id'] == site_id and query['status'] == 'Open':
                discrepancies.append({
                    'type': 'open_query',
                    'patient_id': query['patient_id'],
                    'field': query['form'],
                    'visit': query['folder']
                })

        if not discrepancies:
            return {"message": "No discrepancies found for this site"}

        # Generate queries (limit to first 5 for demo)
        tasks = self.automation_engine.auto_generate_queries_for_site(
            study, site_id, discrepancies[:5]
        )

        self.actions_taken.append({
            "action": "auto_generate_queries",
            "study": study,
            "site_id": site_id,
            "queries_generated": len(tasks),
            "timestamp": datetime.now().isoformat()
        })

        return {
            "queries_generated": len(tasks),
            "queries": [t.output_data for t in tasks if t.output_data.get('success')]
        }

    def chat(self, user_message: str) -> Dict:
        """
        Process user message and potentially execute actions.

        Returns both the response AND any actions taken.
        """
        self.conversation_history.append({"role": "user", "content": user_message})

        # Build tools for function calling
        tools = self._build_tools_schema()

        # Make API call with function calling
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.system_prompt},
                *self.conversation_history
            ],
            tools=tools,
            tool_choice="auto"
        )

        assistant_message = response.choices[0].message
        actions_executed = []

        # Handle tool calls (actions)
        if assistant_message.tool_calls:
            tool_results = []
            for tool_call in assistant_message.tool_calls:
                tool_name = tool_call.function.name
                try:
                    arguments = json.loads(tool_call.function.arguments)
                except:
                    arguments = {}

                # Execute the tool/action
                result = self._execute_tool(tool_name, arguments)
                tool_results.append({
                    "tool": tool_name,
                    "arguments": arguments,
                    "result": result
                })
                actions_executed.append({
                    "action": tool_name,
                    "arguments": arguments
                })

            # Get final response with tool results
            follow_up_messages = [
                {"role": "system", "content": self.system_prompt},
                *self.conversation_history,
                {"role": "assistant", "content": assistant_message.content, "tool_calls": [
                    {"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                    for tc in assistant_message.tool_calls
                ]},
            ]
            for i, tc in enumerate(assistant_message.tool_calls):
                follow_up_messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(tool_results[i]["result"])
                })

            final_response = self.client.chat.completions.create(
                model=self.model,
                messages=follow_up_messages
            )
            response_text = final_response.choices[0].message.content
        else:
            response_text = assistant_message.content

        self.conversation_history.append({"role": "assistant", "content": response_text})

        return {
            "response": response_text,
            "actions_executed": actions_executed,
            "actions_taken_this_session": self.actions_taken
        }

    def _build_tools_schema(self) -> List[Dict]:
        """Build OpenAI tools schema including actions"""
        tools = []

        # Add data tools
        for tool in DATA_TOOLS:
            tools.append({
                "type": "function",
                "function": {
                    "name": tool['name'],
                    "description": tool['description'],
                    "parameters": tool['parameters']
                }
            })

        # Add action tools
        tools.extend([
            {
                "type": "function",
                "function": {
                    "name": "execute_generate_report",
                    "description": "Generate a report (CRA site report, CTT executive report, or Site report)",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "report_type": {"type": "string", "enum": ["cra", "ctt", "site"]},
                            "study": {"type": "string"},
                            "site_id": {"type": "string"}
                        },
                        "required": ["report_type"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "execute_alert_scan",
                    "description": "Scan all data for KRI breaches and generate alerts",
                    "parameters": {"type": "object", "properties": {}}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "execute_create_action_items",
                    "description": "Create prioritized action items for a site",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "study": {"type": "string"},
                            "site_id": {"type": "string"}
                        },
                        "required": ["study", "site_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "execute_auto_generate_queries",
                    "description": "Automatically generate query text for all discrepancies at a site",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "study": {"type": "string"},
                            "site_id": {"type": "string"}
                        },
                        "required": ["study", "site_id"]
                    }
                }
            }
        ])

        return tools

    def _execute_tool(self, tool_name: str, arguments: Dict) -> Dict:
        """Execute a tool by name"""
        # Data tools
        for tool in DATA_TOOLS:
            if tool['name'] == tool_name:
                return tool['function'](**arguments)

        # Action tools
        if tool_name == "execute_generate_report":
            return self._execute_generate_report(**arguments)
        elif tool_name == "execute_alert_scan":
            return self._execute_alert_scan(**arguments)
        elif tool_name == "execute_create_action_items":
            return self._execute_create_action_items(**arguments)
        elif tool_name == "execute_auto_generate_queries":
            return self._execute_auto_generate_queries(**arguments)

        return {"error": f"Unknown tool: {tool_name}"}

    def get_actions_summary(self) -> Dict:
        """Get summary of all actions taken this session"""
        return {
            "total_actions": len(self.actions_taken),
            "actions": self.actions_taken,
            "automation_summary": self.automation_engine.get_task_summary(),
            "alert_summary": self.alert_engine.get_summary()
        }
