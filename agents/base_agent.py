"""
NEXUS CDM Base Agent
====================
Foundation class for all NEXUS CDM agents with OpenAI function calling.

Implements:
- OpenAI API integration with strict mode
- Function/tool calling with JSON schema validation
- Multi-turn conversation support
- Error handling with retry logic
"""

import json
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
from openai import OpenAI
import sys

from config import OPENAI_API_KEY, OPENAI_MODEL


@dataclass
class ToolDefinition:
    """Definition of a callable tool for the agent"""
    name: str
    description: str
    parameters: Dict
    function: Callable


class BaseAgent:
    """
    Base class for NEXUS CDM agents.

    Implements OpenAI function calling with strict mode for reliable
    structured outputs. All specialist agents inherit from this class.

    Per OpenAI best practices:
    - Uses strict mode for schema adherence
    - Handles multiple tool calls in single response
    - Implements error handling with model feedback
    """

    def __init__(
        self,
        name: str,
        system_prompt: str,
        tools: Optional[List[ToolDefinition]] = None,
        model: str = OPENAI_MODEL
    ):
        self.name = name
        self.system_prompt = system_prompt
        self.tools = tools or []
        self.model = model
        self.client = OpenAI(api_key=OPENAI_API_KEY)
        self.conversation_history: List[Dict] = []
        self._tool_functions: Dict[str, Callable] = {}

        # Register tool functions
        for tool in self.tools:
            self._tool_functions[tool.name] = tool.function

    def _build_tools_schema(self) -> List[Dict]:
        """Build OpenAI tools schema from tool definitions"""
        if not self.tools:
            return []

        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                    "strict": True  # Enable strict mode for reliability
                }
            }
            for tool in self.tools
        ]

    def _execute_tool(self, tool_name: str, arguments: Dict) -> str:
        """Execute a tool and return the result"""
        if tool_name not in self._tool_functions:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})

        try:
            result = self._tool_functions[tool_name](**arguments)
            return json.dumps(result, default=str)
        except Exception as e:
            # Per OpenAI best practices: return error to model for handling
            return json.dumps({"error": str(e), "tool": tool_name, "arguments": arguments})

    def chat(self, user_message: str, include_history: bool = True) -> str:
        """
        Send a message and get a response, handling any tool calls.

        Args:
            user_message: The user's query
            include_history: Whether to include conversation history

        Returns:
            The agent's response text
        """
        # Build messages
        messages = [{"role": "system", "content": self.system_prompt}]

        if include_history:
            messages.extend(self.conversation_history)

        messages.append({"role": "user", "content": user_message})

        # Build request
        request_params = {
            "model": self.model,
            "messages": messages,
        }

        if self.tools:
            request_params["tools"] = self._build_tools_schema()
            request_params["tool_choice"] = "auto"

        # Make API call
        response = self.client.chat.completions.create(**request_params)
        assistant_message = response.choices[0].message

        # Handle tool calls if present
        while assistant_message.tool_calls:
            # Add assistant message with tool calls to history
            messages.append({
                "role": "assistant",
                "content": assistant_message.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    }
                    for tc in assistant_message.tool_calls
                ]
            })

            # Execute each tool call
            for tool_call in assistant_message.tool_calls:
                tool_name = tool_call.function.name
                try:
                    arguments = json.loads(tool_call.function.arguments)
                except json.JSONDecodeError:
                    arguments = {}

                result = self._execute_tool(tool_name, arguments)

                # Add tool result to messages
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result
                })

            # Get next response
            response = self.client.chat.completions.create(**request_params)
            assistant_message = response.choices[0].message

        # Store in conversation history
        self.conversation_history.append({"role": "user", "content": user_message})
        self.conversation_history.append({
            "role": "assistant",
            "content": assistant_message.content
        })

        return assistant_message.content

    def reset_conversation(self):
        """Clear conversation history"""
        self.conversation_history = []

    def get_tools_info(self) -> List[Dict]:
        """Get information about available tools"""
        return [
            {
                "name": tool.name,
                "description": tool.description
            }
            for tool in self.tools
        ]


class AgentResponse:
    """Structured response from an agent"""

    def __init__(self, content: str, agent_name: str, tools_used: List[str] = None):
        self.content = content
        self.agent_name = agent_name
        self.tools_used = tools_used or []

    def to_dict(self) -> Dict:
        return {
            "agent": self.agent_name,
            "content": self.content,
            "tools_used": self.tools_used
        }
