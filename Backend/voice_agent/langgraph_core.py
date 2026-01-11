"""
LangGraph Core - Audio-Agnostic Multi-Agent System

This module provides the core LangGraph logic that can be reused across:
- Desktop streaming agent (voice_agent_langgraph.py)
- LiveKit WebRTC agent (voice_agent_livekit.py)
- Future integrations (Twilio, custom WebSocket, etc.)

The graph handles text-based orchestration only:
- Intent classification
- Agent routing
- Response generation
- Transfer detection

Audio processing (STT/TTS) is handled externally by the calling agent.
"""
from typing import Dict, Any, Optional, List
from voice_langgraph.state import VoiceAgentState, create_initial_state
from voice_langgraph.graph import create_voice_agent_graph


class MultiAgentOrchestrator:
    """Audio-agnostic multi-agent orchestrator using LangGraph

    This class wraps the LangGraph state machine and provides a clean API
    for processing text input and generating responses with proper routing.
    """

    def __init__(self):
        """Initialize the multi-agent orchestrator"""
        self.graph = create_voice_agent_graph()
        self.state = create_initial_state()
        self._turn_count = 0

    def process_turn(self, user_text: str) -> Dict[str, Any]:
        """Process a single conversation turn

        Args:
            user_text: Transcribed user speech (from STT)

        Returns:
            Dict containing:
                - response: Agent response text
                - emotion: TTS emotion tag
                - current_agent: Which agent responded
                - should_continue: Whether session should continue
                - metadata: Additional routing/transfer info
        """
        if not user_text.strip():
            return {
                "response": "",
                "emotion": "neutral",
                "current_agent": self.state.get("current_agent", "receptionist"),
                "should_continue": True,
                "metadata": {}
            }

        # Update state with user input
        self.state["transcription"] = user_text

        # Execute graph
        result = self.graph.invoke(self.state)

        # Update persistent state
        self.state = result
        self._turn_count += 1

        # Extract results
        response = result.get("current_agent_response", "")
        emotion = result.get("tts_emotion", "friendly")
        current_agent = result.get("current_agent", "receptionist")
        session_active = result.get("session_active", True)

        # Build metadata
        metadata = {
            "routing_intent": result.get("routing_intent"),
            "previous_agent": result.get("previous_agent"),
            "transfer_reason": result.get("transfer_reason"),
            "should_route": result.get("should_route", False),
            "turn_count": self._turn_count,
            "history_length": len(result.get("conversation_history", []))
        }

        return {
            "response": response,
            "emotion": emotion,
            "current_agent": current_agent,
            "should_continue": session_active,
            "metadata": metadata
        }

    def reset_session(self):
        """Reset conversation state for new session"""
        self.state = create_initial_state()
        self._turn_count = 0

    def set_current_agent(self, agent_id: str):
        """Force-set the current agent

        Args:
            agent_id: Agent to switch to (receptionist, hr, it_support, customer_care, application)
        """
        valid_agents = ["receptionist", "hr", "it_support", "customer_care", "application"]
        if agent_id in valid_agents:
            self.state["current_agent"] = agent_id
            self.state["previous_agent"] = self.state.get("current_agent", "receptionist")
            # Reset routing flags
            self.state["should_route"] = False
            self.state["routing_intent"] = None

    def get_conversation_history(self) -> List[Dict[str, str]]:
        """Get current conversation history

        Returns:
            List of message dicts with role, content, and optional agent
        """
        return self.state.get("conversation_history", [])

    def get_current_agent(self) -> str:
        """Get current active agent

        Returns:
            Agent ID (receptionist, hr, it_support, customer_care)
        """
        return self.state.get("current_agent", "receptionist")

    def get_session_metadata(self) -> Dict[str, Any]:
        """Get session metadata

        Returns:
            Session metadata dict (ticket IDs, case references, etc.)
        """
        return self.state.get("session_metadata", {})

    def set_session_metadata(self, key: str, value: Any):
        """Set session metadata value

        Args:
            key: Metadata key
            value: Metadata value
        """
        if "session_metadata" not in self.state:
            self.state["session_metadata"] = {}
        self.state["session_metadata"][key] = value

    def get_state_snapshot(self) -> Dict[str, Any]:
        """Get full state snapshot for debugging

        Returns:
            Complete state dictionary
        """
        return dict(self.state)


def create_orchestrator() -> MultiAgentOrchestrator:
    """Factory function to create a new orchestrator

    Returns:
        Configured MultiAgentOrchestrator instance
    """
    return MultiAgentOrchestrator()


# Convenience functions for simpler use cases

def process_single_turn(user_text: str, state: Optional[VoiceAgentState] = None) -> tuple:
    """Process a single turn without maintaining state

    Args:
        user_text: User input text
        state: Optional existing state (creates new if None)

    Returns:
        Tuple of (response, emotion, new_state)
    """
    graph = create_voice_agent_graph()

    if state is None:
        state = create_initial_state()

    state["transcription"] = user_text
    result = graph.invoke(state)

    response = result.get("current_agent_response", "")
    emotion = result.get("tts_emotion", "friendly")

    return response, emotion, result


def classify_user_intent(user_text: str) -> Optional[str]:
    """Classify user intent without full graph execution

    Args:
        user_text: User input text

    Returns:
        Intent string (hr, it_support, customer_care) or None
    """
    from agents import routing
    return routing.classify_intent(user_text)


# Agent information helpers

def get_available_agents() -> List[Dict[str, Any]]:
    """Get list of available specialist agents

    Returns:
        List of agent configuration dicts
    """
    from agents import manager

    agents = []
    for agent_id in ["receptionist", "hr", "it_support", "customer_care", "application"]:
        config = manager.get_agent_config(agent_id)
        if config:
            agents.append({
                "id": agent_id,
                "name": config.get("name", agent_id),
                "description": config.get("description", ""),
                "emotions": config.get("emotions", []),
                "specialization": config.get("specialization", [])
            })

    return agents


def get_agent_info(agent_id: str) -> Optional[Dict[str, Any]]:
    """Get detailed agent information

    Args:
        agent_id: Agent identifier

    Returns:
        Agent configuration dict or None
    """
    from agents import manager
    return manager.get_agent_config(agent_id)
