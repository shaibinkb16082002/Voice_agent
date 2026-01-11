"""Intent Classification and Routing Logic

LLM-based approach: Use the LLM to understand user intent from context
"""
from typing import Optional, List, Dict


def classify_intent(user_message: str, conversation_history: List[Dict] = None) -> Optional[str]:
    """Classify user intent using LLM

    Uses the LLM to understand what the user needs based on their message
    and conversation context.

    Args:
        user_message: User's input message
        conversation_history: Conversation history for context

    Returns:
        Intent string (receptionist, hr, it_support, customer_care) or None
    """
    from services import llm

    if conversation_history is None:
        conversation_history = []

    # Skip very short greetings
    message_lower = user_message.lower().strip()
    casual_phrases = ["hello", "hi", "hey", "good morning", "good afternoon", "thanks", "thank you", "bye", "goodbye"]
    if message_lower.rstrip("?!.") in casual_phrases:
        return None

    # Use LLM to classify intent
    classification_prompt = """You are an intent classifier for a company voice assistant.

Based on the user's message, classify their intent into ONE of these categories:
- "hr" - For leave requests, vacation, payroll, salary, benefits, company policies, HR matters
- "it_support" - For technical issues, computer/laptop problems, software issues, password resets, VPN, JIRA tickets, hardware problems, keyboard/mouse issues, network problems
- "customer_care" - For feedback, complaints, general inquiries about products/services
- "application" - For questions about app features, how to use the application, navigation, settings, functionality
- "receptionist" - If the user explicitly asks to go back to receptionist, main menu, or start over
- "none" - For casual conversation, greetings, or unclear intent

Respond with ONLY the category name (hr, it_support, customer_care, application, receptionist, or none). Nothing else."""

    try:
        result = llm.chat(
            message=f"User message: {user_message}",
            agent_id="classifier",
            history=[],
            system_prompt_override=classification_prompt
        )

        if "error" in result:
            return None

        response = result.get("response", "").strip().lower()

        # Extract just the category from the response
        valid_intents = ["hr", "it_support", "customer_care", "application", "receptionist"]
        for intent in valid_intents:
            if intent in response:
                return intent

        return None

    except Exception as e:
        print(f"[Routing] LLM classification error: {e}")
        return None


def detect_transfer_intent(response: str, current_agent: str) -> Optional[str]:
    """Detect if agent response indicates a transfer to another agent

    Looks for transfer phrases in agent response

    Args:
        response: Agent's response text
        current_agent: Current agent ID

    Returns:
        Target agent ID or None
    """
    response_lower = response.lower()

    # Simple phrase detection for agent-initiated transfers
    transfer_indicators = {
        "hr": ["transfer you to hr", "connect you to hr", "hr department", "human resources team"],
        "it_support": ["transfer you to it", "connect you to it", "it support", "technical support"],
        "customer_care": ["transfer you to customer", "connect you to customer", "customer care"],
        "application": ["transfer you to application", "connect you to application", "application support", "app support"]
    }

    for target_agent, phrases in transfer_indicators.items():
        if target_agent != current_agent:
            if any(phrase in response_lower for phrase in phrases):
                return target_agent

    return None
