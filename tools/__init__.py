import json
from langchain_core.tools import Tool

from .weather_tool import weather_tool
from .hotels_tool import hotels_tool
from .flights_tool import flights_tool
from .budget_tool import budget_tool
from .activities_tool import activities_tool

_raw_tools = [
    weather_tool,
    hotels_tool,
    flights_tool,
    budget_tool,
    activities_tool
]

def _create_json_wrapper(tool):
    """
    Wraps a LangChain StructuredTool to natively support reading the entire ReAct single string input.
    Robustly extracts the first JSON object to handle LLMs that hallucinate extra text or 
    double-encode arguments.
    """
    def _unwrap(action_input):
        import re
        import json

        # Already a dict — check for the double-encoded pattern
        if isinstance(action_input, dict):
            values = list(action_input.values())
            if len(values) == 1 and isinstance(values[0], str):
                action_input = values[0]  # extract string for regex parsing below
            else:
                return action_input       # normal dict, use as-is

        # String input — extract the first JSON object {...}
        if isinstance(action_input, str):
            # Try to find a JSON object in the string
            match = re.search(r'\{.*\}', action_input, re.DOTALL)
            if match:
                try:
                    parsed = json.loads(match.group(0))
                    if isinstance(parsed, dict):
                        return parsed
                except (json.JSONDecodeError, ValueError):
                    pass

        return action_input               # fallback: pass raw value

    def wrapper(action_input) -> str:
        try:
            args = _unwrap(action_input)
            return tool.invoke(args)
        except Exception as e:
            return f"Error: {repr(e)}"
            
    return Tool(
        name=tool.name,
        description=tool.description,
        func=wrapper
    )

ALL_TOOLS = [_create_json_wrapper(t) for t in _raw_tools]
