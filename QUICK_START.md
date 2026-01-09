# Quick Start Guide - Multi-Agent Voice System

This guide helps you get the complete voice agent system running with frontend and backend integration.

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Frontend (React)                        │
│           http://localhost:5173                              │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐    │
│  │ Agent Panel │ │ Chat Window │ │ Voice Controls      │    │
│  │ - Status    │ │ - Messages  │ │ - Microphone        │    │
│  │ - Emotions  │ │ - Typing    │ │ - Audio Level       │    │
│  └─────────────┘ └─────────────┘ └─────────────────────┘    │
└────────────────────────┬────────────────────────────────────┘
                         │ WebSocket / REST
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                   Backend (FastAPI)                          │
│           http://localhost:8000                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              LangGraph Orchestrator                  │    │
│  │  ┌────────────┐ ┌────────┐ ┌────────┐ ┌──────────┐ │    │
│  │  │Receptionist│→│   HR   │ │   IT   │ │ Customer │ │    │
│  │  │  (Entry)   │ │ Agent  │ │Support │ │   Care   │ │    │
│  │  └────────────┘ └────────┘ └────────┘ └──────────┘ │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

## Prerequisites

- Python 3.10+
- Node.js 18+
- npm or yarn

## Step 1: Start the Backend

```bash
cd Backend/voice_agent
pip install -r requirements.txt
python start_server.py
```

The backend will start on http://localhost:8000

You should see:
```
==============================================================
  LANGGRAPH MULTI-AGENT VOICE SYSTEM - API SERVER
==============================================================

Backend starting on:
  REST API: http://localhost:8000
  WebSocket: ws://localhost:8000/ws/{session_id}

Available Agents:
  - Receptionist (entry point, routing)
  - HR Agent (leave, policies, payroll)
  - IT Support (tickets, VPN, technical)
  - Customer Care (inquiries, feedback)
```

## Step 2: Start the Frontend

In a new terminal:

```bash
cd Frontend
npm install
npm run dev
```

The frontend will start on http://localhost:5173

## Step 3: Use the System

1. Open http://localhost:5173 in your browser
2. The chat interface will connect automatically
3. Type a message or use voice input
4. Watch the agent routing in action!

### Test Scenarios

**HR Routing:**
- "I want to apply for leave"
- "What is the vacation policy?"
- "How do I check my payroll?"

**IT Support Routing:**
- "My VPN is not working"
- "I need to reset my password"
- "How do I create a Jira ticket?"

**Customer Care Routing:**
- "I want to give feedback"
- "I have a complaint about the service"
- "Can you help me with general information?"

**Agent Transfer:**
- Ask HR "My laptop is broken" → Should transfer to IT
- Ask IT "How many vacation days do I have?" → Should transfer to HR

## API Endpoints

### REST API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /agents | List all agents |
| POST | /chat | Send message |
| GET | /session/{id} | Get session info |
| GET | /session/{id}/history | Get chat history |
| POST | /session/{id}/reset | Reset session |
| DELETE | /session/{id} | Delete session |

### WebSocket

Connect to: `ws://localhost:8000/ws/{session_id}`

**Message Types:**

Send:
```json
{"type": "message", "content": "Your message here"}
{"type": "reset"}
{"type": "ping"}
```

Receive:
```json
{"type": "connected", "session_id": "...", "current_agent": "receptionist"}
{"type": "response", "response": "...", "emotion": "HAPPY", "current_agent": "receptionist"}
{"type": "agent_transfer", "from_agent": "receptionist", "to_agent": "hr"}
{"type": "session_reset", "current_agent": "receptionist"}
```

## Environment Variables

### Backend (.env)

```env
# LLM Configuration
GROQ_API_KEY=your_groq_api_key

# Optional: LiveKit (for WebRTC voice)
LIVEKIT_URL=ws://localhost:7880
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret

# Optional: Chatterbox TTS
CHATTERBOX_API_URL=http://localhost:8003
```

### Frontend (.env)

```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

## Troubleshooting

### Backend Issues

**Import Error:**
```bash
cd Backend/voice_agent
pip install -r requirements.txt
```

**GROQ API Error:**
- Make sure you have a valid GROQ_API_KEY in your .env file
- Get one from https://console.groq.com

### Frontend Issues

**Connection Failed:**
- Make sure the backend is running on port 8000
- Check browser console for CORS errors
- Verify VITE_API_URL in frontend .env

**WebSocket Disconnected:**
- The frontend auto-reconnects up to 5 times
- Check if the backend is still running
- Try refreshing the page

### Agent Not Routing Correctly

- Check the intent keywords in `agents/routing.py`
- Try more specific phrases
- Check backend logs for routing decisions

## File Structure

```
VoiceAgent/
├── Backend/
│   └── voice_agent/
│       ├── api_server.py          # FastAPI server
│       ├── start_server.py        # Quick start script
│       ├── langgraph_core.py      # LangGraph orchestrator
│       ├── voice_langgraph/       # LangGraph implementation
│       │   ├── state.py
│       │   ├── nodes.py
│       │   ├── edges.py
│       │   └── graph.py
│       ├── agents/
│       │   ├── agents.json        # Agent configurations
│       │   ├── manager.py
│       │   ├── routing.py         # Intent classification
│       │   └── prompts/           # System prompts
│       ├── services/
│       │   ├── llm.py
│       │   ├── stt.py
│       │   └── tts.py
│       └── livekit_integration/   # LiveKit WebRTC (optional)
│
└── Frontend/
    ├── src/
    │   ├── App.jsx
    │   ├── components/
    │   │   ├── AgentPanel.jsx
    │   │   ├── ChatInterface.jsx
    │   │   └── VoiceControls.jsx
    │   ├── hooks/
    │   │   ├── useVoiceAgent.js
    │   │   └── useVoiceRecorder.js
    │   └── services/
    │       └── api.js
    └── package.json
```

## Next Steps

1. **Add Voice Input:** The frontend has voice recording support. Connect it to backend STT.

2. **Enable LiveKit:** For full WebRTC voice, configure LiveKit:
   ```bash
   docker run -d -p 7880:7880 -p 7881:7881/udp livekit/livekit-server --dev
   python voice_agent_livekit.py dev
   ```

3. **Customize Agents:** Edit `agents/agents.json` and `agents/prompts/` to customize agent behavior.

4. **Add Knowledge Base:** Implement RAG in `voice_langgraph/knowledge.py` for document-based responses.

5. **Add Tools:** Implement MCP tools in `voice_langgraph/mcp_integration.py` for Jira, HR systems, etc.

## Support

For issues or questions:
- Check the backend logs for errors
- Check browser console for frontend errors
- Review the API documentation at http://localhost:8000/docs
