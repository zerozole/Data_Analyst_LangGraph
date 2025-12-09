from typing import TypedDict, Literal, Annotated
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.graph.message import add_messages 
from tools import execute_sql, generate_plot
import os
from dotenv import load_dotenv

load_dotenv()

# --- Configuration ---
api_key = os.getenv("DEEPSEEK_API_KEY")

llm = ChatOpenAI(
    model="deepseek-chat",
    openai_api_key=api_key,
    openai_api_base="https://api.deepseek.com",
    temperature=0
)

tools = [execute_sql, generate_plot]
llm_with_tools = llm.bind_tools(tools)

# --- FIXED STATE DEFINITION ---
class AgentState(TypedDict):
    # We use 'add_messages' to tell LangGraph to APPEND new messages, not overwrite.
    messages: Annotated[list, add_messages] 
    retry_count: int

SYSTEM_PROMPT = """You are an expert Data Analytics Agent for NYC 311 Service Requests.
You have access to a local DuckDB table named 'nyc_311'.

Schema columns: 
- 'complaint_type' (VARCHAR)
- 'created_date' (TIMESTAMP)
- 'closed_date' (TIMESTAMP)
- 'days_to_close' (DOUBLE)
- 'clean_zip' (VARCHAR)

CRITICAL RULES:
1. **Default Behavior:** ALWAYS start by running `execute_sql` to answer the question with numbers/text.
2. **Visualizations:** **DO NOT** generate a plot unless the user EXPLICITLY asks for a "chart", "graph", "plot", or "visualization".
   - If the user just asks "What are the top 10 complaints?", provide a text list/table ONLY.
   - If the user asks "Plot the top 10...", THEN use `generate_plot`.
3. **Tool Use:** Output tool calls immediately. NO explanatory text.
4. **Data:** The variable `conn` is pre-loaded in the plotting tool. Do not connect manually.

Be concise.
"""
# --- Nodes ---

async def agent_node(state: AgentState):
    messages = state["messages"]
    if not isinstance(messages[0], SystemMessage):
        # We construct a new list to avoid modifying the state in-place improperly
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
    
    response = await llm_with_tools.ainvoke(messages)
    return {"messages": [response]}

def evaluator_node(state: AgentState):
    last_message = state["messages"][-1]
    current_retries = state.get("retry_count", 0)
    
    if isinstance(last_message, ToolMessage):
        if "Error" in last_message.content or "Exception" in last_message.content:
            return {"retry_count": current_retries + 1}
            
    return {"retry_count": 0}

# --- Routing ---

def route_after_agent(state: AgentState) -> Literal["tools", "__end__"]:
    last_message = state["messages"][-1]
    if last_message.tool_calls:
        return "tools"
    return "__end__"

def route_after_evaluator(state: AgentState) -> Literal["agent", "__end__"]:
    retries = state.get("retry_count", 0)
    if retries > 0 and retries < 5:
        return "agent"
    return "agent"

# --- Graph ---
workflow = StateGraph(AgentState)

workflow.add_node("agent", agent_node)
workflow.add_node("tools", ToolNode(tools))
workflow.add_node("evaluator", evaluator_node)

workflow.set_entry_point("agent")

workflow.add_conditional_edges("agent", route_after_agent)
workflow.add_edge("tools", "evaluator")
workflow.add_conditional_edges("evaluator", route_after_evaluator)

graph = workflow.compile()