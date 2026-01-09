"""LangGraph Node Implementations

Each node processes the state and returns state updates.
Nodes are audio-agnostic - they process text, not audio directly.
"""
import re
from typing import Dict, Any
from .state import VoiceAgentState


def audio_input_node(state: VoiceAgentState) -> Dict[str, Any]:
    """Process audio buffer → transcription

    Phase 1: Basic implementation that expects transcription already in state
    Phase 4: Will integrate with actual audio processing

    Args:
        state: Current conversation state

    Returns:
        State updates with transcription and user message
    """
    # For Phase 1, we assume transcription is already set
    # In Phase 4, this will call services.stt.transcribe_file()

    transcription = state.get("transcription", "")

    if not transcription:
        # No transcription available
        return {
            "current_user_message": "",
            "conversation_history": []
        }

    # Add user message to conversation history
    return {
        "current_user_message": transcription,
        "conversation_history": [{
            "role": "user",
            "content": transcription
        }]
    }


def receptionist_node(state: VoiceAgentState) -> Dict[str, Any]:
    """Receptionist agent - entry point

    Hybrid approach:
    - If explicit intent detected -> auto-route immediately (even on first message)
    - If unclear -> greet first, then ask for clarification

    Args:
        state: Current conversation state

    Returns:
        State updates with agent response
    """
    from services import llm
    from agents import manager, routing

    user_message = state.get("current_user_message", "")
    history = state.get("conversation_history", [])

    # Check if first message
    is_first_message = len([msg for msg in history if msg["role"] == "user"]) <= 1

    # ALWAYS classify intent first (even on first message)
    intent = routing.classify_intent(user_message, history)

    # Only route to OTHER agents, not to self (receptionist)
    if intent and intent != "receptionist":
        # Clear intent detected - route immediately with a handoff message
        agent_names = {
            "hr": "HR",
            "it_support": "IT Support",
            "customer_care": "Customer Care"
        }
        agent_name = agent_names.get(intent, intent)
        response = f"[FRIENDLY] I'll connect you to {agent_name} right away."
        should_route = True
    elif is_first_message:
        # No clear intent on first message - greet and ask
        response = "[HAPPY] Hello! I'm your virtual assistant. How can I help you today? I can assist with HR matters, IT support, or general inquiries."
        should_route = False
    else:
        # Subsequent message with unclear intent - use LLM to respond
        system_prompt = manager.get_agent_system_prompt("receptionist")

        try:
            llm_result = llm.chat(
                message=user_message,
                agent_id="receptionist",
                history=history[-10:],
                system_prompt_override=system_prompt
            )

            if "error" in llm_result:
                response = "[FRIENDLY] I'm having trouble processing that. Could you please rephrase?"
            else:
                response = llm_result.get("response", "")

        except Exception as e:
            print(f"Error in receptionist_node: {e}")
            response = "[FRIENDLY] I apologize, I'm experiencing technical difficulties. Please try again."

        should_route = False

    # Extract emotion from response
    emotion = _extract_emotion_from_response(response)

    return {
        "current_agent_response": response,
        "tts_emotion": emotion,
        "routing_intent": intent,
        "should_route": should_route,
        "conversation_history": [{
            "role": "assistant",
            "content": response,
            "agent": "receptionist"
        }]
    }


def routing_node(state: VoiceAgentState) -> Dict[str, Any]:
    """Route to specialist agent based on intent

    Phase 2: Maps routing_intent to target agent

    Args:
        state: Current conversation state

    Returns:
        State updates with new current_agent
    """
    intent = state.get("routing_intent")
    current = state.get("current_agent", "receptionist")

    # Intent → Agent mapping
    intent_to_agent = {
        "receptionist": "receptionist",
        "hr": "hr",
        "it_support": "it_support",
        "customer_care": "customer_care"
    }

    target_agent = intent_to_agent.get(intent)

    if target_agent:
        return {
            "current_agent": target_agent,
            "previous_agent": current,
            "transfer_reason": f"User intent classified as {intent}"
        }

    # No routing needed, stay with current agent
    return {}


def hr_node(state: VoiceAgentState) -> Dict[str, Any]:
    """HR specialist agent

    Phase 2: Handle HR queries with PROFESSIONAL/CALM tone

    Args:
        state: Current conversation state

    Returns:
        State updates with agent response
    """
    from services import llm
    from agents import manager, routing

    user_message = state.get("current_user_message", "")
    history = state.get("conversation_history", [])

    # FIRST: Check if user wants to transfer to a different agent
    transfer_intent = routing.classify_intent(user_message, history)
    if transfer_intent and transfer_intent != "hr":
        # User wants a different department - route directly to them (no handoff message)
        # The new agent will respond to the user's actual request
        return {
            "routing_intent": transfer_intent,
            "should_route": True
        }

    # Load system prompt from template
    system_prompt = manager.get_agent_system_prompt("hr")

    try:
        llm_result = llm.chat(
            message=user_message,
            agent_id="hr",
            history=history[-10:],
            system_prompt_override=system_prompt
        )

        if "error" in llm_result:
            response = "[PROFESSIONAL] I apologize, I'm having trouble accessing that information. Could you please try again?"
        else:
            response = llm_result.get("response", "")

        # Check if HR agent wants to transfer to another agent (from LLM response)
        transfer_intent = routing.detect_transfer_intent(response, "hr")
        should_route = (transfer_intent is not None)

    except Exception as e:
        print(f"Error in hr_node: {e}")
        response = "[CALM] I'm experiencing technical difficulties. Please try again in a moment."
        transfer_intent = None
        should_route = False

    # Extract emotion from response
    emotion = _extract_emotion_from_response(response)

    return {
        "current_agent_response": response,
        "tts_emotion": emotion,
        "routing_intent": transfer_intent,
        "should_route": should_route,
        "conversation_history": [{
            "role": "assistant",
            "content": response,
            "agent": "hr"
        }]
    }


def it_node(state: VoiceAgentState) -> Dict[str, Any]:
    """IT Support specialist agent

    Phase 2: Handle IT support queries with CALM/NEUTRAL tone

    Args:
        state: Current conversation state

    Returns:
        State updates with agent response
    """
    from services import llm
    from agents import manager, routing

    user_message = state.get("current_user_message", "")
    history = state.get("conversation_history", [])

    # FIRST: Check if user wants to transfer to a different agent
    transfer_intent = routing.classify_intent(user_message, history)
    if transfer_intent and transfer_intent != "it_support":
        # User wants a different department - route directly to them (no handoff message)
        # The new agent will respond to the user's actual request
        return {
            "routing_intent": transfer_intent,
            "should_route": True
        }

    # Load system prompt from template
    system_prompt = manager.get_agent_system_prompt("it_support")

    try:
        llm_result = llm.chat(
            message=user_message,
            agent_id="it_support",
            history=history[-10:],
            system_prompt_override=system_prompt
        )

        if "error" in llm_result:
            response = "[CALM] I'm having trouble processing your request. Please try again."
        else:
            response = llm_result.get("response", "")

        # Check for transfer intent (from LLM response)
        transfer_intent = routing.detect_transfer_intent(response, "it_support")
        should_route = (transfer_intent is not None)

    except Exception as e:
        print(f"Error in it_node: {e}")
        response = "[NEUTRAL] I'm experiencing technical issues. Please try again."
        transfer_intent = None
        should_route = False

    # Extract emotion from response
    emotion = _extract_emotion_from_response(response)

    return {
        "current_agent_response": response,
        "tts_emotion": emotion,
        "routing_intent": transfer_intent,
        "should_route": should_route,
        "conversation_history": [{
            "role": "assistant",
            "content": response,
            "agent": "it_support"
        }]
    }


def customer_care_node(state: VoiceAgentState) -> Dict[str, Any]:
    """Customer Care specialist agent

    Phase 2: Handle general inquiries with FRIENDLY/EXCITED tone

    Args:
        state: Current conversation state

    Returns:
        State updates with agent response
    """
    from services import llm
    from agents import manager, routing

    user_message = state.get("current_user_message", "")
    history = state.get("conversation_history", [])

    # FIRST: Check if user wants to transfer to a different agent
    transfer_intent = routing.classify_intent(user_message, history)
    if transfer_intent and transfer_intent != "customer_care":
        # User wants a different department - route directly to them (no handoff message)
        # The new agent will respond to the user's actual request
        return {
            "routing_intent": transfer_intent,
            "should_route": True
        }

    # Load system prompt from template
    system_prompt = manager.get_agent_system_prompt("customer_care")

    try:
        llm_result = llm.chat(
            message=user_message,
            agent_id="customer_care",
            history=history[-10:],
            system_prompt_override=system_prompt
        )

        if "error" in llm_result:
            response = "[FRIENDLY] I'm sorry, I'm having trouble right now. Could you please try again?"
        else:
            response = llm_result.get("response", "")

        # Check for transfer intent (from LLM response)
        transfer_intent = routing.detect_transfer_intent(response, "customer_care")
        should_route = (transfer_intent is not None)

    except Exception as e:
        print(f"Error in customer_care_node: {e}")
        response = "[FRIENDLY] Oops! I'm having technical difficulties. Please try again."
        transfer_intent = None
        should_route = False

    # Extract emotion from response
    emotion = _extract_emotion_from_response(response)

    return {
        "current_agent_response": response,
        "tts_emotion": emotion,
        "routing_intent": transfer_intent,
        "should_route": should_route,
        "conversation_history": [{
            "role": "assistant",
            "content": response,
            "agent": "customer_care"
        }]
    }


def tts_output_node(state: VoiceAgentState) -> Dict[str, Any]:
    """TTS output preparation

    Phase 4: In streaming mode, TTS is handled externally
    This node just validates the response is ready for TTS

    Args:
        state: Current conversation state

    Returns:
        State updates (minimal - TTS happens externally)
    """
    response = state.get("current_agent_response", "")
    emotion = state.get("tts_emotion", "neutral")

    if not response:
        print("⚠ Warning: tts_output_node called with no response")
        return {}

    # In streaming mode, the actual TTS call happens in the
    # LangGraphStreamingVoiceAgent._process_speech() method
    # This node just passes through for graph flow

    return {}


def continue_or_end_node(state: VoiceAgentState) -> Dict[str, Any]:
    """Determine if conversation should continue

    Checks for farewell keywords to end session gracefully.

    Args:
        state: Current conversation state

    Returns:
        State updates with session_active flag
    """
    last_message = state.get("current_user_message", "").lower()

    # Farewell keywords
    farewell_keywords = [
        "bye", "goodbye", "good bye", "see you", "talk to you later",
        "that's all", "that is all", "nothing else", "quit", "exit", "stop"
    ]

    # Check if user is ending conversation
    if any(keyword in last_message for keyword in farewell_keywords):
        return {"session_active": False}

    # Continue conversation
    return {"session_active": True}


# ========== Helper Functions ==========

def _extract_emotion_from_response(response: str) -> str:
    """Extract emotion tag from response

    Args:
        response: Agent response with emotion tag like [HAPPY] or [FRIENDLY]

    Returns:
        Emotion string (lowercase) for TTS
    """
    emotion_pattern = r'^\[?(EXCITED|HAPPY|SAD|ANGRY|CALM|FRIENDLY|NEUTRAL|PROFESSIONAL)\]?\s*'
    match = re.match(emotion_pattern, response, re.IGNORECASE)

    if match:
        emotion = match.group(1).lower()

        # Map to valid TTS emotions
        emotion_map = {
            "excited": "excited",
            "happy": "happy",
            "sad": "sad",
            "angry": "angry",
            "calm": "calm",
            "friendly": "friendly",
            "neutral": "neutral",
            "professional": "professional"
        }

        return emotion_map.get(emotion, "friendly")

    # Default emotion
    return "friendly"


def _remove_emotion_tags(text: str) -> str:
    """Remove emotion tags from text

    Args:
        text: Text with emotion tags like [HAPPY] or [FRIENDLY]

    Returns:
        Clean text without emotion tags
    """
    emotion_pattern = r'^\[?(EXCITED|HAPPY|SAD|ANGRY|CALM|FRIENDLY|NEUTRAL|PROFESSIONAL)\]?\s*'
    clean_text = re.sub(emotion_pattern, '', text, flags=re.IGNORECASE).strip()
    return clean_text
