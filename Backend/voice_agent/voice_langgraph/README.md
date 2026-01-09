# LangGraph Multi-Agent Voice System

Complete implementation of a multi-agent voice system using LangGraph for intelligent routing and conversation orchestration.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    User Speech Input                         │
└───────────────────┬─────────────────────────────────────────┘
                    │
                    ▼
        ┌───────────────────────┐
        │   audio_input_node    │  STT (Whisper)
        │  - Transcribe speech  │
        └───────────┬───────────┘
                    │
                    ▼
        ┌───────────────────────┐
        │  receptionist_node    │  Entry Point
        │  - Greet user         │
        │  - Classify intent    │
        │  - Decide routing     │
        └───────────┬───────────┘
                    │
          ┌─────────┴─────────┐
          │ should_route?     │
          └─────────┬─────────┘
                    │
        ┌───────────┴───────────┐
        │  Yes         No       │
        ▼              ▼         │
┌───────────────┐    TTS ───────┘
│ routing_node  │
│ Map intent to │
│ specialist    │
└───────┬───────┘
        │
   ┌────┴────┬────────┬─────────┐
   │         │        │         │
   ▼         ▼        ▼         ▼
┌──────┐ ┌───────┐ ┌────────┐
│  HR  │ │  IT   │ │Customer│
│ Node │ │Support│ │  Care  │
└──┬───┘ └───┬───┘ └────┬───┘
   │         │          │
   └─────────┴──────────┘
             │
   ┌─────────┴─────────┐
   │ Transfer needed?  │
   └─────────┬─────────┘
             │
     ┌───────┴───────┐
     │ Yes      No   │
     ▼               ▼
  routing_node   tts_output_node
                     │
                     ▼
          ┌─────────────────────┐
          │ continue_or_end     │
          │ - Check for goodbye │
          └─────────┬───────────┘
                    │
                    ▼
                   END
```

## System Components

### Core Files

#### `state.py`
Defines the central state schema tracked across all agents:
- **Conversation State**: History, current message, agent response
- **Agent Routing**: Current/previous agent, routing intent, transfer reason
- **Voice Processing**: Transcription, TTS emotion
- **Session Context**: User info, metadata, flags

#### `nodes.py`
Implements all agent node functions:
- `audio_input_node` - Process transcription
- `receptionist_node` - Entry point, greets and classifies intent
- `routing_node` - Maps intent to specialist agent
- `hr_node` - HR queries (leave, policies, payroll)
- `it_node` - IT support (tickets, VPN, tech issues)
- `customer_care_node` - General inquiries, feedback
- `tts_output_node` - Prepare TTS output
- `continue_or_end_node` - Session control

#### `edges.py`
Conditional routing functions:
- `route_from_receptionist` - Route to specialist or handle directly
- `route_from_routing` - Select specialist based on intent
- `route_from_specialists` - Detect transfers between specialists
- `route_after_continue` - Loop or end session

#### `graph.py`
Builds the LangGraph state machine:
- Adds all nodes
- Connects nodes with conditional edges
- Compiles graph for execution

#### `utils.py`
Helper functions:
- `render_agent_prompt` - Dynamic prompt rendering with RAG context
- `format_conversation_history` - History management
- `debug_state` - State debugging
- Transfer greeting generation

### Extension Points (Phases 6-7)

#### `knowledge.py` - RAG Integration (Phase 6)
Placeholder functions for knowledge base integration:
- `retrieve_knowledge_base` - Vector search (ChromaDB/FAISS)
- `initialize_knowledge_bases` - Load vector stores per agent
- `add_document_to_knowledge_base` - Dynamic KB updates
- `search_knowledge_base` - Advanced filtered search

**Future Implementation:**
```python
# Install: pip install chromadb sentence-transformers
from chromadb import Client
from sentence_transformers import SentenceTransformer

# Per-agent knowledge collections:
# - HR: hr_policies.txt
# - IT Support: it_kb_articles.txt
# - Customer Care: customer_faqs.txt
```

#### `mcp_integration.py` - Tool Calling (Phase 7)
Placeholder functions for MCP (Model Context Protocol) integration:
- `call_mcp_servers` - Execute external tools
- `get_available_tools` - Tool definitions for LLM
- `execute_tool` - Direct tool execution
- `get_mcp_server_status` - Health checks

**Tool Examples:**
- HR: `check_leave_balance`, `submit_leave_request`
- IT: `create_jira_ticket`, `check_vpn_status`, `reset_password`
- Customer Care: `log_feedback`, `escalate_complaint`

## Agent Configurations

### Receptionist
- **Role**: Entry point, greeting, intent classification
- **Emotions**: FRIENDLY, HAPPY
- **Routing**: Can route to HR, IT Support, Customer Care

### HR Representative
- **Specialization**: Leave management, policies, payroll, benefits
- **Emotions**: PROFESSIONAL, CALM
- **Transfer**: Can transfer to IT Support for tech issues

### IT Support
- **Specialization**: Jira tickets, VPN, hardware, software, network
- **Emotions**: CALM, NEUTRAL
- **Transfer**: Can transfer to HR for policy questions

### Customer Care
- **Specialization**: General inquiries, product info, feedback, complaints
- **Emotions**: FRIENDLY, EXCITED
- **Transfer**: Can route to specialists as needed

## Conversation Flow Examples

### Example 1: HR Leave Request
```
User: "I want to apply for leave"
Receptionist: [HAPPY] I'll connect you to HR right away.
→ Routes to HR Agent
HR: [PROFESSIONAL] Hello, I'm from HR. I'd be happy to help with your leave request.
```

### Example 2: IT VPN Issue with Transfer
```
User: "My VPN is not working"
Receptionist: [FRIENDLY] Let me connect you to IT Support.
→ Routes to IT Agent
IT: [CALM] Hi, this is IT Support. Let me troubleshoot your VPN connection.
User: "Also, how many vacation days do I have left?"
IT: [CALM] That's an HR-related question. Let me transfer you to HR.
→ Transfers to HR Agent (conversation history preserved)
HR: [PROFESSIONAL] Hello, I'm from HR. I can check your leave balance.
```

### Example 3: Unclear Intent
```
User: "I need help"
Receptionist: [FRIENDLY] I'd be happy to help! Could you tell me more about what you need?
User: "I want to give feedback about a product"
Receptionist: [HAPPY] Let me connect you to Customer Care.
→ Routes to Customer Care Agent
Customer Care: [EXCITED] Hi! I'd love to hear your feedback!
```

## Integration with Streaming Voice Agent

The LangGraph system integrates with `voice_agent_langgraph.py` for real-time voice interaction:

```python
from voice_langgraph.state import create_initial_state
from voice_langgraph.graph import create_voice_agent_graph

# Initialize graph
graph = create_voice_agent_graph()
state = create_initial_state()

# Process user speech
state["transcription"] = transcription
result = graph.invoke(state)

# Extract response
response = result["current_agent_response"]
emotion = result["tts_emotion"]

# Speak with TTS
tts.speak(response, emotion=emotion)
```

## State Management

### Persistent State
The LangGraph system maintains persistent state across conversation turns:
- **Conversation history** preserved during agent transfers
- **Current agent** tracking for multi-turn conversations
- **Session metadata** for context (ticket IDs, case references)

### State Updates
Each node returns partial state updates:
```python
return {
    "current_agent_response": response,
    "tts_emotion": emotion,
    "routing_intent": intent,
    "conversation_history": [new_message]
}
```

LangGraph automatically merges updates using the `operator.add` reducer for lists.

## Routing Logic

### Intent Classification (Hybrid Approach)

**Method 1: Keyword Matching (Fast)**
```python
INTENT_KEYWORDS = {
    "hr": ["leave", "vacation", "payroll", "salary", "policy"],
    "it_support": ["vpn", "laptop", "password", "ticket"],
    "customer_care": ["feedback", "complaint", "product"]
}
```

**Method 2: LLM Classification (Fallback)**
- Used when keywords don't match
- For longer messages (>3 words)
- Future: Full LLM-based intent classification

### Transfer Detection

Agents can trigger transfers by:
1. **Response phrases**: "Let me transfer you to IT Support"
2. **Keyword detection**: User mentions other department topics
3. **Explicit routing**: Agent sets `should_route` flag

## Performance

### Target Latency (same as original system)
- **STT (Whisper)**: ~1.78s
- **LLM (Groq)**: ~0.59s
- **LangGraph overhead**: <100ms (state management + routing)
- **TTS (Chatterbox)**: <1s
- **Total per turn**: ~3-4s

### Optimization
- Agent configurations cached in memory
- Minimal LLM calls for intent classification (keyword first)
- Conversation history limited to last 10 exchanges

## Extension Guide

### Adding a New Agent

**1. Update `agents/agents.json`:**
```json
{
  "finance": {
    "id": "finance",
    "name": "Finance Representative",
    "description": "Invoices, expenses, reimbursements",
    "personality": "professional",
    "emotions": ["PROFESSIONAL", "CALM"],
    "specialization": ["invoices", "expense_reports"],
    "system_prompt_template": "finance_prompt.txt"
  }
}
```

**2. Create prompt template `agents/prompts/finance_prompt.txt`:**
```
You are a finance representative.

EXPERTISE: Invoices, expense reports, reimbursements

EMOTION STYLE: [PROFESSIONAL] or [CALM]

Keep responses professional and accurate (2-3 sentences).
```

**3. Add node to `voice_langgraph/nodes.py`:**
```python
def finance_node(state: VoiceAgentState) -> Dict[str, Any]:
    """Finance specialist - invoices, expenses"""
    from services import llm
    from agents import manager, routing

    system_prompt = manager.get_agent_system_prompt("finance")
    # ... (copy from hr_node template)
```

**4. Update routing keywords in `agents/routing.py`:**
```python
INTENT_KEYWORDS = {
    "hr": ["leave", "vacation"],
    "it_support": ["vpn", "laptop"],
    "finance": ["invoice", "expense", "reimbursement"],  # NEW
}
```

**5. Wire to graph in `voice_langgraph/graph.py`:**
```python
graph.add_node("finance_node", finance_node)

graph.add_conditional_edges(
    "routing_node",
    route_from_routing,
    {
        "hr_node": "hr_node",
        "it_node": "it_node",
        "finance_node": "finance_node",  # NEW
        "customer_care_node": "customer_care_node"
    }
)
```

### Enabling RAG (Phase 6)

**1. Install dependencies:**
```bash
pip install chromadb sentence-transformers
```

**2. Prepare knowledge documents:**
```
voice_langgraph/knowledge/collections/
├── hr_policies.txt
├── it_kb_articles.txt
└── customer_faqs.txt
```

**3. Update `agents/agents.json`:**
```json
{
  "hr": {
    "knowledge_base": {
      "enabled": true,
      "collection_name": "hr_policies",
      "top_k": 3
    }
  }
}
```

**4. Implement `retrieve_knowledge_base()` in `knowledge.py`:**
```python
from chromadb import Client
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('all-MiniLM-L6-v2')
client = Client()

def retrieve_knowledge_base(query, agent_id, top_k=3):
    collection = client.get_collection(f"{agent_id}_knowledge")
    embedding = model.encode([query])[0]
    results = collection.query(query_embeddings=[embedding], n_results=top_k)
    return "\n".join(results['documents'][0])
```

**5. Use in agent nodes:**
```python
def hr_node(state):
    # Retrieve context
    context = retrieve_knowledge_base(user_message, "hr")

    # Inject into prompt
    system_prompt = render_agent_prompt("hr", {"knowledge_context": context})

    # Call LLM with enriched context
    llm_result = llm.chat(message, system_prompt_override=system_prompt)
```

### Enabling MCP Tools (Phase 7)

**1. Install MCP SDK:**
```bash
pip install mcp anthropic-mcp
```

**2. Create MCP server:**
```python
# mcp_servers/hr_server.py
from mcp import Server

server = Server()

@server.tool()
def check_leave_balance(employee_id: str):
    # Query HR database
    return {"balance": 15, "used": 5}

server.run(port=8100)
```

**3. Update `agents/agents.json`:**
```json
{
  "hr": {
    "mcp_tools": {
      "enabled": true,
      "available_tools": ["check_leave_balance", "submit_leave_request"]
    }
  }
}
```

**4. Implement tool calling in nodes:**
```python
def hr_node(state):
    tools = get_available_tools("hr")

    # LLM with tools
    llm_result = llm.chat(message, tools=tools)

    # Execute tool calls
    if "tool_calls" in llm_result:
        tool_results = call_mcp_servers(state, "hr")
        # Inject results back into conversation
```

## Testing

### Manual Testing Scenarios

Run `voice_agent_langgraph.py` and test:

1. **HR Routing**: "I want to apply for leave"
2. **IT Routing**: "My VPN is not working"
3. **Customer Care**: "I want to give feedback"
4. **Transfer**: Ask HR about laptop → transfers to IT
5. **Unclear Intent**: "I need help" → receptionist asks for clarification

### Debug Output

Enable state debugging:
```python
from voice_langgraph.utils import debug_state

result = graph.invoke(state)
print(debug_state(result))
```

Output:
```
========== Voice Agent State ==========
Current Agent: hr
Previous Agent: receptionist
Routing Intent: hr
Should Route: False
Session Active: True
TTS Emotion: professional
User Message: I want to apply for leave
Agent Response: [PROFESSIONAL] I'd be happy to help with your leave request.
Conversation Length: 4 messages
======================================
```

## Dependencies

```
langgraph>=0.2.45
langgraph-checkpoint>=2.0.2
langchain-core>=0.3.21
langchain-groq>=0.2.1
```

## Future Enhancements

- **Phase 6**: RAG with ChromaDB/FAISS
- **Phase 7**: MCP tool calling (Jira, HR systems, VPN)
- **Phase 8**: LiveKit integration for web/mobile/phone
- **Phase 9**: Analytics dashboard
- **Phase 10**: Multi-language support
- **Phase 11**: Voice cloning (Piper)

## File Structure

```
voice_langgraph/
├── __init__.py
├── state.py              # State schema
├── nodes.py              # Agent nodes
├── edges.py              # Routing logic
├── graph.py              # Graph construction
├── utils.py              # Helper functions
├── knowledge.py          # RAG placeholders (Phase 6)
├── mcp_integration.py    # MCP placeholders (Phase 7)
└── README.md             # This file
```

## License

Part of the VoiceAgent project.
