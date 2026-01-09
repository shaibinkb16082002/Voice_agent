"""Agent Manager Module - Direct function calls (no HTTP)"""
import json
import os

# Global agents dict
_AGENTS = {}


def load_agents():
    """Load agent configurations from agents.json"""
    global _AGENTS

    agents_file = os.path.join(os.path.dirname(__file__), "agents.json")

    if os.path.exists(agents_file):
        with open(agents_file, 'r') as f:
            _AGENTS = json.load(f)
        print(f"✓ Loaded {len(_AGENTS)} agents from {agents_file}")
    else:
        # Default agents
        _AGENTS = {
            "mia": {
                "id": "mia",
                "name": "Mia",
                "description": "Warm, caring companion with emotional intelligence",
                "personality": "emotional",
                "voice": "female",
                "emoji": "💕"
            },
            "assistant": {
                "id": "assistant",
                "name": "Professional Assistant",
                "description": "Efficient and knowledgeable professional helper",
                "personality": "professional",
                "voice": "female",
                "emoji": "💼"
            },
            "expert": {
                "id": "expert",
                "name": "Technical Expert",
                "description": "Deep technical knowledge and analytical thinking",
                "personality": "technical",
                "voice": "male",
                "emoji": "🔬"
            }
        }
        print(f"✓ Using default agents")

    return _AGENTS


def list_agents():
    """Get all agents"""
    if not _AGENTS:
        load_agents()
    return list(_AGENTS.values())


def get_agent(agent_id: str):
    """Get specific agent by ID"""
    if not _AGENTS:
        load_agents()
    return _AGENTS.get(agent_id)
