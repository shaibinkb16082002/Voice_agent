"""LangGraph State Machine Construction

Builds the multi-agent voice system as a state graph.
"""
from langgraph.graph import StateGraph, END
from .state import VoiceAgentState
from .nodes import (
    audio_input_node,
    receptionist_node,
    routing_node,
    hr_node,
    it_node,
    customer_care_node,
    tts_output_node,
    continue_or_end_node
)
from .edges import (
    route_after_continue,
    route_from_audio_input,
    route_from_receptionist,
    route_from_routing,
    route_from_specialists
)


def create_voice_agent_graph():
    """Build the LangGraph state machine for voice agent

    Phase 2: Multi-agent routing with specialist agents
    - Receptionist classifies intent and routes
    - Specialist agents handle domain-specific queries
    - Agents can transfer to each other

    Returns:
        Compiled StateGraph ready for execution
    """
    # Create state graph
    graph = StateGraph(VoiceAgentState)

    # ========== Add Nodes ==========

    # Audio input (Phase 1: expects transcription in state)
    graph.add_node("audio_input_node", audio_input_node)

    # Receptionist (entry agent with routing)
    graph.add_node("receptionist_node", receptionist_node)

    # Routing node (maps intent to specialist)
    graph.add_node("routing_node", routing_node)

    # Specialist agents
    graph.add_node("hr_node", hr_node)
    graph.add_node("it_node", it_node)
    graph.add_node("customer_care_node", customer_care_node)

    # TTS output
    graph.add_node("tts_output_node", tts_output_node)

    # Continue or end decision
    graph.add_node("continue_or_end_node", continue_or_end_node)

    # ========== Add Edges ==========

    # Set entry point
    graph.set_entry_point("audio_input_node")

    # Audio input routes to the correct agent based on current_agent state
    # This allows manual agent selection from sidebar to work
    graph.add_conditional_edges(
        "audio_input_node",
        route_from_audio_input,
        {
            "receptionist_node": "receptionist_node",
            "hr_node": "hr_node",
            "it_node": "it_node",
            "customer_care_node": "customer_care_node"
        }
    )

    # Receptionist decides: route to specialist or handle directly
    graph.add_conditional_edges(
        "receptionist_node",
        route_from_receptionist,
        {
            "routing_node": "routing_node",
            "tts_output_node": "tts_output_node"
        }
    )

    # Routing node selects specialist based on intent
    graph.add_conditional_edges(
        "routing_node",
        route_from_routing,
        {
            "receptionist_node": "receptionist_node",
            "hr_node": "hr_node",
            "it_node": "it_node",
            "customer_care_node": "customer_care_node",
            "tts_output_node": "tts_output_node"  # Fallback
        }
    )

    # Specialist agents can transfer or proceed to TTS
    for specialist_node in ["hr_node", "it_node", "customer_care_node"]:
        graph.add_conditional_edges(
            specialist_node,
            route_from_specialists,
            {
                "routing_node": "routing_node",  # Transfer to another specialist
                "tts_output_node": "tts_output_node"  # No transfer, speak response
            }
        )

    # TTS always goes to continue/end check
    graph.add_edge("tts_output_node", "continue_or_end_node")

    # Always end after one turn - external caller handles loop
    # This prevents infinite recursion
    graph.add_edge("continue_or_end_node", END)

    # ========== Compile Graph ==========

    return graph.compile()
