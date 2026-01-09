"""LangGraph Utility Functions

Helper functions for state management, formatting, and debugging.
"""
from typing import List, Dict, Any
from .state import VoiceAgentState


def format_conversation_history(state: VoiceAgentState, max_exchanges: int = 10) -> List[Dict[str, str]]:
    """Format conversation history for LLM

    Args:
        state: Current conversation state
        max_exchanges: Maximum number of exchanges to include (each exchange = user + assistant)

    Returns:
        Formatted conversation history
    """
    history = state.get("conversation_history", [])

    # Take last N exchanges (each exchange = 2 messages)
    recent_history = history[-(max_exchanges * 2):]

    return recent_history


def get_agent_name(agent_id: str) -> str:
    """Get human-readable agent name

    Args:
        agent_id: Agent identifier (receptionist, hr, it_support, customer_care)

    Returns:
        Human-readable agent name
    """
    agent_names = {
        "receptionist": "Virtual Receptionist",
        "hr": "HR Representative",
        "it_support": "IT Support",
        "customer_care": "Customer Care"
    }

    return agent_names.get(agent_id, agent_id.title())


def count_agent_messages(state: VoiceAgentState, agent_id: str) -> int:
    """Count messages from specific agent

    Args:
        state: Current conversation state
        agent_id: Agent identifier

    Returns:
        Number of messages from this agent
    """
    history = state.get("conversation_history", [])

    count = sum(
        1 for msg in history
        if msg.get("role") == "assistant" and msg.get("agent") == agent_id
    )

    return count


def is_first_agent_message(state: VoiceAgentState, agent_id: str) -> bool:
    """Check if this is the agent's first message

    Args:
        state: Current conversation state
        agent_id: Agent identifier

    Returns:
        True if agent hasn't spoken yet
    """
    return count_agent_messages(state, agent_id) == 0


def debug_state(state: VoiceAgentState) -> str:
    """Format state for debugging

    Args:
        state: Current conversation state

    Returns:
        Formatted debug string
    """
    lines = [
        "========== Voice Agent State ==========",
        f"Current Agent: {state.get('current_agent')}",
        f"Previous Agent: {state.get('previous_agent')}",
        f"Routing Intent: {state.get('routing_intent')}",
        f"Should Route: {state.get('should_route')}",
        f"Session Active: {state.get('session_active')}",
        f"TTS Emotion: {state.get('tts_emotion')}",
        f"User Message: {state.get('current_user_message', '')}",
        f"Agent Response: {state.get('current_agent_response', '')}",
        f"Conversation Length: {len(state.get('conversation_history', []))} messages",
        f"Session Metadata: {state.get('session_metadata', {})}",
        "======================================"
    ]

    return "\n".join(lines)


def summarize_conversation(history: List[Dict[str, str]], max_length: int = 200) -> str:
    """Create brief summary of conversation

    Phase 7+: Will use LLM for intelligent summarization
    Phase 1: Simple concatenation

    Args:
        history: Conversation history
        max_length: Maximum summary length

    Returns:
        Brief conversation summary
    """
    if not history:
        return "No conversation yet"

    # Simple approach: last few messages
    recent = history[-4:]  # Last 2 exchanges

    summary_parts = []
    for msg in recent:
        role = msg.get("role", "")
        content = msg.get("content", "")[:50]  # First 50 chars
        summary_parts.append(f"{role}: {content}")

    summary = " | ".join(summary_parts)

    if len(summary) > max_length:
        summary = summary[:max_length] + "..."

    return summary


def render_agent_prompt(agent_id: str, context: Dict[str, Any] = None) -> str:
    """Render agent system prompt from template with dynamic values.

    Allows easy editing without code changes. Supports RAG context injection.

    Args:
        agent_id: Agent identifier
        context: Optional context dict (knowledge_context, user_info, etc.)

    Returns:
        Rendered system prompt string
    """
    from agents import manager

    if context is None:
        context = {}

    config = manager.get_agent_config(agent_id)

    # Get base prompt from template
    base_prompt = manager.get_agent_system_prompt(agent_id)

    # Prepare template variables
    variables = {
        "agent_name": config.get("name", agent_id),
        "specialization": "\n".join(f"- {s}" for s in config.get("specialization", [])),
        "allowed_emotions": ", ".join(config.get("emotions", ["NEUTRAL"])),
        "personality": config.get("personality", "neutral"),
    }

    # Add RAG context if provided
    if context.get("knowledge_context"):
        rag_prefix = f"""[KNOWLEDGE BASE CONTEXT]
{context['knowledge_context']}

Use the above context to answer user questions accurately.
If the context doesn't contain relevant info, say "I don't have that information."

"""
        base_prompt = rag_prefix + base_prompt

    # Add MCP tools info if enabled
    mcp_config = manager.get_agent_mcp_config(agent_id)
    if mcp_config.get("enabled"):
        tools = mcp_config.get("available_tools", [])
        tools_info = f"""

AVAILABLE TOOLS: {", ".join(tools)}
Use tools when appropriate to help the user.
"""
        base_prompt = base_prompt + tools_info

    return base_prompt


def get_transfer_greeting(source_agent: str, target_agent: str) -> str:
    """Generate transfer greeting message.

    Args:
        source_agent: Agent transferring from
        target_agent: Agent transferring to

    Returns:
        Appropriate greeting message
    """
    from agents import manager

    target_config = manager.get_agent_config(target_agent)
    target_name = target_config.get("name", target_agent.title())

    greetings = {
        "hr": f"[PROFESSIONAL] Hello, I'm from HR. I'll help you with your request.",
        "it_support": f"[CALM] Hi, this is IT Support. Let me assist you with that.",
        "customer_care": f"[FRIENDLY] Hello! I'm from Customer Care. How can I help you?"
    }

    return greetings.get(target_agent, f"Hello, I'm {target_name}.")


# Phase 6: RAG Integration (imported from knowledge.py)
# Import placeholder functions for use in agent nodes

try:
    from .knowledge import (
        retrieve_knowledge_base,
        initialize_knowledge_bases,
        add_document_to_knowledge_base,
        search_knowledge_base,
        get_knowledge_base_stats
    )
except ImportError:
    # Fallback if knowledge.py not available
    def retrieve_knowledge_base(query: str, agent_id: str, top_k: int = 3) -> str:
        return ""

    def initialize_knowledge_bases() -> Dict[str, Any]:
        return {}

    def add_document_to_knowledge_base(agent_id: str, document: str, metadata: Dict = None):
        pass

    def search_knowledge_base(agent_id: str, query: str, filters: Dict = None, top_k: int = 3) -> List[Dict]:
        return []

    def get_knowledge_base_stats(agent_id: str) -> Dict:
        return {}


# Phase 7: MCP Integration (imported from mcp_integration.py)
# Import placeholder functions for use in agent nodes

try:
    from .mcp_integration import (
        call_mcp_servers,
        get_available_tools,
        execute_tool,
        register_mcp_server,
        get_mcp_server_status
    )
except ImportError:
    # Fallback if mcp_integration.py not available
    def call_mcp_servers(state: VoiceAgentState, agent_id: str) -> Dict[str, Any]:
        return {}

    def get_available_tools(agent_id: str) -> List[Dict[str, Any]]:
        return []

    def execute_tool(agent_id: str, tool_name: str, parameters: Dict) -> Dict:
        return {"success": False, "error": "MCP not available"}

    def register_mcp_server(agent_id: str, server_config: Dict):
        pass

    def get_mcp_server_status(agent_id: str) -> Dict:
        return {"connected": False}
