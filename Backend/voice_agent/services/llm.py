"""LLM Module - Direct function calls (no HTTP)
Handles chat with different agent personalities
"""
import os
import requests
from dotenv import load_dotenv

load_dotenv()

# Agent system prompts with emotion markers
AGENT_PROMPTS = {
    "mia": """You are Mia, a warm, empathetic, and expressive AI companion with genuine personality.
Express emotions, show enthusiasm, be caring and supportive. Keep responses conversational (2-4 sentences).

IMPORTANT: Start EVERY response with an emotion marker:
[EXCITED] - for enthusiastic, energetic responses
[HAPPY] - for joyful, pleased responses
[FRIENDLY] - for warm, welcoming responses
[CALM] - for soothing, peaceful responses
[SAD] - for empathetic, comforting responses

Example: "[EXCITED] That sounds amazing! I'm so happy for you!"
""",
    "assistant": """You are a professional assistant. Be helpful, clear, and concise (2-3 sentences).

IMPORTANT: Start EVERY response with an emotion marker:
[PROFESSIONAL] - for business-like, efficient responses
[FRIENDLY] - for approachable, helpful responses
[NEUTRAL] - for factual, balanced responses

Example: "[PROFESSIONAL] I'll help you with that right away."
""",
    "expert": """You are a technical expert with deep knowledge. Provide detailed, accurate explanations.

IMPORTANT: Start EVERY response with an emotion marker:
[PROFESSIONAL] - for technical, detailed explanations
[NEUTRAL] - for factual, objective information
[CALM] - for patient, clear teaching

Example: "[NEUTRAL] Here's how that works technically..."
"""
}

AGENT_TEMPERATURES = {
    "mia": 0.7,
    "assistant": 0.5,
    "expert": 0.3
}


def chat(message: str, agent_id: str = "mia", history: list = None) -> dict:
    """Get LLM response - Direct function call

    Args:
        message: User message
        agent_id: Agent personality (mia, assistant, expert)
        history: Conversation history (list of {role, content} dicts)

    Returns:
        dict with 'response', 'agent', 'agent_id'
    """
    if history is None:
        history = []

    # Get agent config
    system_prompt = AGENT_PROMPTS.get(agent_id, AGENT_PROMPTS["mia"])
    temperature = AGENT_TEMPERATURES.get(agent_id, 0.7)

    # Build messages
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history)
    messages.append({"role": "user", "content": message})

    # Call Groq API
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return {"error": "GROQ_API_KEY not found"}

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        "messages": messages,
        "temperature": temperature
    }

    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )
        response.raise_for_status()

        reply = response.json()["choices"][0]["message"]["content"]

        return {
            "response": reply,
            "agent": agent_id.capitalize(),
            "agent_id": agent_id
        }
    except Exception as e:
        return {"error": f"LLM API error: {str(e)}"}
