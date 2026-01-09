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


def chat(message: str, agent_id: str = "mia", history: list = None, system_prompt_override: str = None) -> dict:
    """Get LLM response - Direct function call

    Args:
        message: User message
        agent_id: Agent personality (mia, assistant, expert)
        history: Conversation history (list of {role, content} dicts)
        system_prompt_override: Optional custom system prompt (overrides agent default)

    Returns:
        dict with 'response', 'agent', 'agent_id'
    """
    if history is None:
        history = []

    # Get agent config
    if system_prompt_override:
        system_prompt = system_prompt_override
    else:
        system_prompt = AGENT_PROMPTS.get(agent_id, AGENT_PROMPTS["mia"])

    temperature = AGENT_TEMPERATURES.get(agent_id, 0.7)

    # Build messages - only include role and content (GROQ rejects extra properties)
    messages = [{"role": "system", "content": system_prompt}]
    for h in history:
        # Sanitize history - only keep role and content
        clean_msg = {"role": h.get("role", "user"), "content": h.get("content", "")}
        messages.append(clean_msg)
    messages.append({"role": "user", "content": message})

    # Debug: Print message keys to verify no extra properties
    print(f"[LLM] Messages count: {len(messages)}, keys per msg: {[list(m.keys()) for m in messages[:4]]}")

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
        print(f"[LLM] Calling GROQ API for agent: {agent_id}")
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )

        if response.status_code != 200:
            print(f"[LLM] GROQ API error {response.status_code}: {response.text}")
            return {"error": f"GROQ API error: {response.status_code}"}

        result = response.json()
        reply = result["choices"][0]["message"]["content"]
        print(f"[LLM] Got response: {reply[:50]}...")

        return {
            "response": reply,
            "agent": agent_id.capitalize(),
            "agent_id": agent_id
        }
    except requests.exceptions.Timeout:
        print("[LLM] Request timeout")
        return {"error": "LLM request timeout"}
    except requests.exceptions.RequestException as e:
        print(f"[LLM] Request error: {e}")
        return {"error": f"LLM request error: {str(e)}"}
    except Exception as e:
        print(f"[LLM] Unexpected error: {e}")
        return {"error": f"LLM error: {str(e)}"}
