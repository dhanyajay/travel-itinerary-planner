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
    If the ReAct agent passes a raw string (which is JSON), we parse it here and pass it 
    as kwargs to the target tool. This permanently fixes the ValidationError for missing arguments.
    """
    def wrapper(action_input: str) -> str:
        try:
            # If the parser successfully output a dict somehow, pass it through directly
            if isinstance(action_input, dict):
                return tool.invoke(action_input)
            
            # Usually ReAct parser yields a JSON string mapping for the arguments
            args = json.loads(action_input)
            if isinstance(args, dict):
                return tool.invoke(args)
            return tool.invoke(action_input)
        except json.JSONDecodeError:
            # Fallback for old simple string arguments
            return tool.invoke(action_input)
        except Exception as e:
            return f"Error: {repr(e)}"
            
    return Tool(
        name=tool.name,
        description=tool.description,
        func=wrapper
    )

ALL_TOOLS = [_create_json_wrapper(t) for t in _raw_tools]
