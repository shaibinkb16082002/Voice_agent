"""LangGraph Edge Functions

Conditional routing logic that determines which node to execute next
based on the current state.
"""
from typing import Literal
from .state import VoiceAgentState


def route_from_audio_input(state: VoiceAgentState) -> Literal["receptionist_node", "hr_node", "it_node", "customer_care_node"]:
    """Route from audio input to the correct agent based on current_agent state

    When user manually selects an agent, we skip receptionist routing and go directly
    to that agent. Only use receptionist when current_agent is "receptionist".

    Args:
        state: Current conversation state

    Returns:
        Next node name
    """
    current_agent = state.get("current_agent", "receptionist")

    agent_to_node = {
        "receptionist": "receptionist_node",
        "hr": "hr_node",
        "it_support": "it_node",
        "customer_care": "customer_care_node"
    }

    return agent_to_node.get(current_agent, "receptionist_node")


def route_after_continue(state: VoiceAgentState) -> Literal["audio_input_node", "END"]:
    """Route after continue_or_end_node

    Phase 1: Simple loop or end
    Phase 4: Will integrate with actual audio input

    Args:
        state: Current conversation state

    Returns:
        Next node name or END
    """
    if state.get("session_active", True):
        # Continue conversation - loop back to audio input
        return "audio_input_node"
    else:
        # End session
        return "END"


def route_from_receptionist(state: VoiceAgentState) -> Literal["routing_node", "tts_output_node"]:
    """Route from receptionist based on intent classification

    Phase 2: If intent detected, route to specialist. Otherwise, go to TTS.

    Args:
        state: Current conversation state

    Returns:
        Next node name
    """
    should_route = state.get("should_route", False)

    if should_route:
        # Intent detected, route to specialist
        return "routing_node"
    else:
        # No intent or unclear, receptionist handles it
        return "tts_output_node"


def route_from_routing(state: VoiceAgentState) -> Literal["receptionist_node", "hr_node", "it_node", "customer_care_node", "tts_output_node"]:
    """Select specialist agent based on routing intent

    Phase 2: Map intent to specific agent node

    Always routes to the new agent node so they can handle the user's message.
    The handoff message from the previous agent will be in conversation history.

    Args:
        state: Current conversation state

    Returns:
        Next node name
    """
    intent = state.get("routing_intent")

    # Intent → Node mapping - always go to the target agent
    intent_to_node = {
        "receptionist": "receptionist_node",
        "hr": "hr_node",
        "it_support": "it_node",
        "customer_care": "customer_care_node"
    }

    return intent_to_node.get(intent, "tts_output_node")


def route_from_specialists(state: VoiceAgentState) -> Literal["routing_node", "tts_output_node"]:
    """Route from specialist agents

    Phase 2: Check if specialist wants to transfer to another agent

    Args:
        state: Current conversation state

    Returns:
        Next node name
    """
    should_route = state.get("should_route", False)

    if should_route:
        # Transfer detected, route to another specialist
        return "routing_node"
    else:
        # No transfer needed, proceed to TTS
        return "tts_output_node"
