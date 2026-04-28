import os
import asyncio
import json
from typing import AsyncGenerator
from dotenv import load_dotenv
from langchain_groq import ChatGroq


# 1. create_react_agent
try:
    from langchain_classic.agents import create_react_agent
except ImportError:
    try:
        from langchain.agents import create_react_agent
    except ImportError:
        try:
            from langchain.agents.react.agent import create_react_agent
        except ImportError:
            from langchain_core.agents import create_react_agent

# 2. AgentExecutor
try:
    from langchain_classic.agents import AgentExecutor
except ImportError:
    from langchain.agents import AgentExecutor

# 3. PromptTemplate
try:
    from langchain_core.prompts import PromptTemplate
except ImportError:
    from langchain.prompts import PromptTemplate

# 4. Async callback base class
try:
    from langchain_core.callbacks import AsyncCallbackHandler
except ImportError:
    from langchain.callbacks.base import AsyncCallbackHandler

from tools import ALL_TOOLS

load_dotenv()

# ── ReAct prompt template ───
_PROMPT_TEMPLATE = """You are an expert travel itinerary planner for Indian destinations.

You have access to the following tools:
{tools}

STRICT RULES:
1. Call flights_tool FIRST with origin, destination, travel_class.
2. Allocate 40% of remaining budget to hotel. Call hotels_tool with per-night limit.
3. Call weather_tool for live forecast and packing advice.
4. Call activities_tool to find things to do at the destination.
5. Call budget_tool LAST with all collected costs. If within_budget is false, attempt to reduce hotel tier or swap activities ONCE, then call budget_tool again.
6. Write the Final Answer regardless of whether you are within budget. If over budget, just note it in the itinerary. Do NOT keep calling tools indefinitely.
7. CRITICAL: Format EVERY step exactly as "Thought: <your reasoning>" followed by "Action: <tool name>" and "Action Input: <json_object_of_arguments>".
8. DO NOT add any extra text, comments, or "waiting" messages inside or after the Action Input JSON.
9. NEVER GENERATE THE "Observation:" SECTION YOURSELF! You must STOP your response immediately after completing the "Action Input:" JSON.
10. CRITICAL: DO NOT wrap the Action Input in markdown code blocks (```json). Provide the raw JSON object immediately after "Action Input: ".
11. ALWAYS end your response with "Final Answer: " followed by the complete day-by-day markdown itinerary and a Budget Summary table.

Use EXACTLY this format (no deviations):

Question: {input}
Thought: I need to find flight options first.
Action: flights_tool
Action Input: {{"origin": "Delhi", "destination": "Mumbai", "travel_class": "Economy"}}
Observation: <tool result here>
...
Thought: I have all the data. Writing the itinerary.
Final Answer: <full markdown itinerary>

Available tool names: {tool_names}

Begin!

Question: {input}
Thought:{agent_scratchpad}"""


# ── Streaming callback ─────
class _StreamingCallback(AsyncCallbackHandler):

    def __init__(self, queue: asyncio.Queue):
        self.q = queue
        self._final_answer_started = False
        self._token_buffer = ""

    async def on_llm_new_token(self, token: str, **_):
        if not token:
            return

        if not self._final_answer_started:
            self._token_buffer += token
            if "Final Answer:" in self._token_buffer:
                self._final_answer_started = True
                # Extract anything after "Final Answer:" in current buffer
                parts = self._token_buffer.split("Final Answer:", 1)
                after = parts[1] if len(parts) > 1 else ""
                if after:
                    await self.q.put({"type": "token", "text": after.lstrip()})
        else:
            await self.q.put({"type": "token", "text": token})

    async def on_agent_action(self, action, **_):
        step_text = f"Calling **{action.tool}**"
        try:
            inp = json.loads(action.tool_input) if isinstance(action.tool_input, str) else action.tool_input
            # Show key args only, skip large payloads
            short = {k: v for k, v in inp.items() if k not in ("items",)}
            if short:
                step_text += f" → {short}"
        except Exception:
            pass
        await self.q.put({"type": "step", "text": step_text})

    async def on_tool_end(self, output: str, **_):
        # Parse budget result so UI can show the structured summary
        try:
            parsed = json.loads(output)
            if "within_budget" in parsed:
                await self.q.put({"type": "budget_check", "data": parsed})
                return
        except Exception:
            pass
        await self.q.put({"type": "step", "text": "  ✓ Tool responded"})

    async def on_agent_finish(self, finish, **_):
        # If we reached the end but never detected "Final Answer:" in the stream,
        # flush the final output as tokens so the user sees the result.
        if not getattr(self, "_final_answer_started", False):
            output = finish.return_values.get("output", "")
            if "Agent stopped due to iteration limit" in output:
                await self.q.put({"type": "error", "text": "Agent got stuck and could not complete the itinerary. Please try adjusting your preferences or budget."})
            elif output:
                # Some agents include "Final Answer:" in the return_values['output'] string, 
                # others clean it. We'll strip it just in case.
                clean_output = output.replace("Final Answer:", "").lstrip()
                await self.q.put({"type": "token", "text": clean_output})
        
        await self.q.put({"type": "_agent_done"})

    async def on_chat_model_start(self, serialized, messages, **kwargs):
        pass

    async def on_llm_start(self, serialized, prompts, **kwargs):
        pass

# ── Agent factory ──────
def build_agent() -> AgentExecutor:
    llm = ChatGroq(
    groq_api_key=os.getenv("GROQ_API_KEY"),
    model_name=os.getenv("MODEL_NAME", "llama-3.3-70b-versatile"),
    temperature=0 
)
    prompt = PromptTemplate(
        input_variables=["input", "agent_scratchpad", "tools", "tool_names"],
        template=_PROMPT_TEMPLATE,
    )

    agent = create_react_agent(llm=llm, tools=ALL_TOOLS, prompt=prompt)

    return AgentExecutor(
        agent=agent,
        tools=ALL_TOOLS,
        verbose=True,           # logs full Thought/Action/Observation chain to console
        max_iterations=5,      # enough for 2 budget correction rounds
        handle_parsing_errors=True,
        return_intermediate_steps=True,
    )


# ── Streaming runner ───
async def stream_itinerary(trip: dict) -> AsyncGenerator[dict, None]:
    queue: asyncio.Queue = asyncio.Queue()
    callback = _StreamingCallback(queue)

    # Build human-readable user input for the agent
    user_input = (
        f"Plan a {trip['days']}-day trip from {trip['origin']} to {trip['destination']}. "
        f"Total budget: Rs {trip['budget']}. "
        f"Travel class: {trip.get('travel_class', 'Economy')}. "
        f"Style: {trip.get('preference', 'budget')}. "
        f"Pace: {trip.get('pace', 'relaxed')}. "
        f"Provide a complete day-by-day itinerary with real hotel names, "
        f"activities, flight details, and a final budget breakdown table."
    )

    async def _run():
        loop = asyncio.get_event_loop()
        try:
            agent = build_agent()
            await loop.run_in_executor(
                None,
                lambda: agent.invoke(
                    {"input": user_input},
                    config={"callbacks": [callback]},
                ),
            )
        except Exception as e:
            await queue.put({"type": "error", "text": str(e)})
        finally:
            await queue.put({"type": "_end"})

    asyncio.create_task(_run())

    # Drain queue and forward to caller
    itinerary_buffer = []

    while True:
        event = await queue.get()

        if event["type"] == "_end":
            # Flush any remaining itinerary buffer
            if itinerary_buffer:
                yield {"type": "itinerary", "text": "".join(itinerary_buffer)}
            yield {"type": "done"}
            break

        elif event["type"] == "_agent_done":
            continue

        elif event["type"] == "token":
            # Buffer tokens — final answer is the itinerary
            itinerary_buffer.append(event["text"])
            yield event   # also stream token-by-token for live display

        else:
            yield event