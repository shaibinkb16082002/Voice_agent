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
        with open(agents_file, 'r', encoding='utf-8') as f:
            _AGENTS = json.load(f)
        print(f"[OK] Loaded {len(_AGENTS)} agents from {agents_file}")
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
        print(f"[OK] Using default agents")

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


def get_agent_config(agent_id: str) -> dict:
    """Get full agent configuration

    Args:
        agent_id: Agent identifier

    Returns:
        Agent configuration dict
    """
    if not _AGENTS:
        load_agents()
    return _AGENTS.get(agent_id, {})


def get_agent_system_prompt(agent_id: str) -> str:
    """Load system prompt template for agent

    Args:
        agent_id: Agent identifier

    Returns:
        System prompt string
    """
    config = get_agent_config(agent_id)
    template_file = config.get("system_prompt_template")

    if template_file:
        # Load from file
        prompt_path = os.path.join(os.path.dirname(__file__), "prompts", template_file)
        if os.path.exists(prompt_path):
            with open(prompt_path, 'r', encoding='utf-8') as f:
                return f.read()

    # Fallback to basic prompt
    return f"You are a helpful {config.get('personality', 'professional')} assistant."


def get_agent_emotions(agent_id: str) -> list:
    """Get allowed emotions for agent

    Args:
        agent_id: Agent identifier

    Returns:
        List of emotion strings
    """
    config = get_agent_config(agent_id)
    return config.get("emotions", ["NEUTRAL"])


def get_agent_llm_config(agent_id: str) -> dict:
    """Get LLM configuration for agent

    Args:
        agent_id: Agent identifier

    Returns:
        LLM config dict with temperature, max_tokens, etc.
    """
    config = get_agent_config(agent_id)
    return config.get("llm_config", {
        "temperature": 0.7,
        "max_tokens": 200
    })


def get_agent_knowledge_config(agent_id: str) -> dict:
    """Get knowledge base configuration for agent

    PLACEHOLDER for Phase 6 (RAG)

    Args:
        agent_id: Agent identifier

    Returns:
        Knowledge base config dict
    """
    config = get_agent_config(agent_id)
    return config.get("knowledge_base", {"enabled": False})


def get_agent_mcp_config(agent_id: str) -> dict:
    """Get MCP tools configuration for agent

    PLACEHOLDER for Phase 7 (MCP)

    Args:
        agent_id: Agent identifier

    Returns:
        MCP tools config dict
    """
    config = get_agent_config(agent_id)
    return config.get("mcp_tools", {"enabled": False})


def get_transfer_keywords(agent_id: str) -> list:
    """Get transfer detection keywords for agent

    Args:
        agent_id: Agent identifier

    Returns:
        List of keywords that trigger transfer to another agent
    """
    config = get_agent_config(agent_id)
    return config.get("transfer_keywords", [])


def get_transfer_target(agent_id: str) -> str:
    """Get transfer target agent ID

    Args:
        agent_id: Current agent identifier

    Returns:
        Target agent ID for transfers
    """
    config = get_agent_config(agent_id)
    return config.get("transfer_to", None)
