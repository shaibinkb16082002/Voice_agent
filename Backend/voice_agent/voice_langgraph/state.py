"""LangGraph State Schema

Defines the central state tracked across all agents in the multi-agent system.
"""
from typing import TypedDict, Annotated, Literal, List, Dict, Optional, Any
from operator import add


class VoiceAgentState(TypedDict):
    """Central state tracked across all agents

    This state is preserved and updated as the conversation flows through
    different agent nodes (receptionist, HR, IT, customer care).
    """

    # ========== Voice Processing State ==========
    audio_buffer: Optional[str]  # Path to temp audio file
    transcription: str  # Latest STT output
    tts_emotion: str  # Current emotion for TTS (FRIENDLY, PROFESSIONAL, CALM, etc.)

    # ========== Conversation State ==========
    # Using Annotated with 'add' operator to accumulate messages across nodes
    conversation_history: Annotated[List[Dict[str, str]], add]
    current_user_message: str  # Latest user input
    current_agent_response: str  # Latest agent response

    # ========== Agent Routing State ==========
    current_agent: Literal["receptionist", "hr", "it_support", "customer_care", "END"]
    previous_agent: Optional[str]  # For transfer context
    routing_intent: Optional[str]  # Classified user intent (hr, it, customer_care, etc.)
    transfer_reason: Optional[str]  # Why agent transfer occurred

    # ========== Context Preservation ==========
    user_name: Optional[str]  # Extracted user identity
    session_metadata: Dict[str, Any]  # Ticket numbers, case IDs, employee ID, etc.

    # ========== Execution Flags ==========
    should_route: bool  # Whether to trigger routing logic
    transfer_approved: bool  # User confirmed transfer
    session_active: bool  # Control loop continuation


def create_initial_state() -> VoiceAgentState:
    """Create initial state for a new conversation session

    Returns:
        VoiceAgentState with default values
    """
    return {
        # Voice processing
        "audio_buffer": None,
        "transcription": "",
        "tts_emotion": "friendly",

        # Conversation
        "conversation_history": [],
        "current_user_message": "",
        "current_agent_response": "",

        # Routing
        "current_agent": "receptionist",
        "previous_agent": None,
        "routing_intent": None,
        "transfer_reason": None,

        # Context
        "user_name": None,
        "session_metadata": {},

        # Flags
        "should_route": False,
        "transfer_approved": False,
        "session_active": True
    }
