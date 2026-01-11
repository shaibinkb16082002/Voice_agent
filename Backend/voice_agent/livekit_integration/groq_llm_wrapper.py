"""Simple LangGraph wrapper for Groq LLM to make it LiveKit-compatible"""
import os
from typing import Annotated
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode
from langchain_groq import ChatGroq
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
import logging

logger = logging.getLogger(__name__)


def create_groq_llm_graph():
    """Create a simple LangGraph that wraps ChatGroq for LiveKit compatibility"""

    # Initialize Groq LLM
    llm = ChatGroq(
        model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        temperature=0.7,
        groq_api_key=os.getenv("GROQ_API_KEY")
    )

    # Define the agent node
    def call_model(state: MessagesState):
        """Call the Groq LLM with the current messages"""
        messages = state["messages"]
        response = llm.invoke(messages)
        return {"messages": [response]}

    # Build the graph
    workflow = StateGraph(MessagesState)
    workflow.add_node("agent", call_model)
    workflow.add_edge(START, "agent")
    workflow.add_edge("agent", END)

    graph = workflow.compile()

    logger.info("✅ Groq LLM graph created successfully")
    return graph


# Pre-compile the graph at module level
GROQ_LLM_GRAPH = None

try:
    GROQ_LLM_GRAPH = create_groq_llm_graph()
    logger.info("✅ Groq LLM graph pre-compiled")
except Exception as e:
    logger.error(f"❌ Failed to create Groq LLM graph: {e}")
