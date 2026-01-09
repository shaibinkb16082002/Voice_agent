# Voice Agent - Frontend & Backend Integration

Complete implementation of a modern web frontend for your LangGraph-based Multi-Agent Voice System.

## What Was Built

### 1. **FastAPI Backend Wrapper** (`Backend/voice_agent/api_server.py`)
   - REST API endpoints for chat, agents, sessions
   - WebSocket support for real-time communication
   - Session management for multiple concurrent users
   - CORS enabled for frontend integration
   - Full integration with your existing LangGraph orchestrator

### 2. **React Frontend** (`Frontend/`)
   - Modern, responsive UI with Tailwind CSS
   - Real-time chat interface
   - Voice recording with Web Speech API
   - Agent panel showing current agent and specializations
   - Voice controls with audio level visualization
   - Quick action buttons for common queries
   - WebSocket integration for instant updates
   - Agent transfer notifications

### 3. **Components Created**
   - `Header.jsx` - Navigation with reset and settings
   - `AgentPanel.jsx` - Shows current agent, emotions, and available agents
   - `ChatInterface.jsx` - Message display and text input
   - `VoiceControls.jsx` - Microphone and speaker controls
   - `useVoiceAgent.js` - Custom hook for agent state management
   - `useVoiceRecorder.js` - Voice recording logic
   - `api.js` - API service layer with REST and WebSocket

## Quick Start

### Step 1: Start Backend Server

**Windows:**
```bash
./start_backend.bat
```

**Mac/Linux:**
```bash
chmod +x start_backend.sh
./start_backend.sh
```

**Or manually:**
```bash
cd Backend/voice_agent
python api_server.py
```

Backend runs on: `http://localhost:8000`

### Step 2: Start Frontend

**Windows:**
```bash
./start_frontend.bat
```

**Mac/Linux:**
```bash
chmod +x start_frontend.sh
./start_frontend.sh
```

**Or manually:**
```bash
cd Frontend
npm run dev
```

Frontend runs on: `http://localhost:5173`

### Step 3: Open Browser

Navigate to `http://localhost:5173` and start chatting!

## Features Showcase

### Multi-Agent Routing
- **Receptionist**: Greets and routes to specialists
- **HR Agent**: Leave requests, payroll, policies
- **IT Support**: Technical issues, VPN, hardware
- **Customer Care**: Feedback, complaints, product info

### Real-Time Communication
- WebSocket for instant message delivery
- Agent transfer notifications
- Typing indicators
- Connection status monitoring

### Voice Input
- Click-to-record microphone button
- Audio level visualization
- Web Speech API integration
- Automatic transcription and sending

### Beautiful UI
- Dark theme with gradient accents
- Smooth animations and transitions
- Responsive layout (mobile, tablet, desktop)
- Emoji-based agent avatars
- Emotion indicators for agents

## API Endpoints

### REST API
- `GET /` - Health check
- `GET /agents` - List all available agents
- `POST /chat` - Send a message
- `GET /session/{id}` - Get session info
- `GET /session/{id}/history` - Get conversation history
- `POST /session/{id}/reset` - Reset session
- `DELETE /session/{id}` - Delete session

### WebSocket
- `ws://localhost:8000/ws/{session_id}` - Real-time chat

## Configuration

### Backend `.env`
```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

### Frontend `.env`
```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

## Architecture

```
User Browser
     ↓
React Frontend (Vite)
     ↓
WebSocket + REST API
     ↓
FastAPI Server
     ↓
LangGraph Multi-Agent Orchestrator
     ↓
Individual Agents (Receptionist, HR, IT, Customer Care)
     ↓
LLM API (Groq/Gemini)
```

## Testing Scenarios

### 1. Basic Greeting
```
User: "Hello"
Expected: Receptionist greets and offers assistance
```

### 2. HR Routing
```
User: "I need to apply for leave"
Expected: Auto-routes to HR Agent
```

### 3. IT Routing
```
User: "My VPN is not connecting"
Expected: Auto-routes to IT Support Agent
```

### 4. Customer Care Routing
```
User: "I want to give feedback"
Expected: Auto-routes to Customer Care Agent
```

### 5. Agent Transfer
```
User: (talking to HR) "Actually, I have a laptop issue"
Expected: Transfers from HR to IT Support with context preserved
```

## File Structure

```
VoiceAgent/
├── Backend/
│   └── voice_agent/
│       ├── api_server.py          # NEW: FastAPI server
│       ├── langgraph_core.py      # Your existing orchestrator
│       ├── agents/
│       │   ├── agents.json        # Agent configurations
│       │   └── prompts/           # Agent system prompts
│       └── .env                   # Backend config
│
├── Frontend/
│   ├── src/
│   │   ├── components/            # React components
│   │   │   ├── Header.jsx
│   │   │   ├── AgentPanel.jsx
│   │   │   ├── ChatInterface.jsx
│   │   │   └── VoiceControls.jsx
│   │   ├── hooks/                 # Custom hooks
│   │   │   ├── useVoiceAgent.js
│   │   │   └── useVoiceRecorder.js
│   │   ├── services/              # API layer
│   │   │   └── api.js
│   │   ├── App.jsx                # Main app
│   │   ├── App.css                # Styles
│   │   └── main.jsx               # Entry point
│   ├── .env                       # Frontend config
│   └── package.json               # Dependencies
│
├── start_backend.bat/.sh          # Quick start scripts
├── start_frontend.bat/.sh
├── SETUP_GUIDE.md                 # Detailed setup guide
└── README_FRONTEND.md             # This file
```

## Customization

### Adding New Agents
1. Edit `Backend/voice_agent/agents/agents.json`
2. Create system prompt in `agents/prompts/`
3. Update routing keywords
4. Restart backend - frontend updates automatically

### Styling
- Edit `Frontend/src/App.css` for custom animations
- Edit `Frontend/src/index.css` for global styles
- Modify Tailwind classes in components

### Voice Settings
- Edit `Frontend/src/hooks/useVoiceRecorder.js`
- Adjust audio settings (sample rate, channels)
- Configure Web Speech API parameters

## Browser Compatibility

| Feature | Chrome | Firefox | Safari | Edge |
|---------|--------|---------|--------|------|
| Chat | ✅ | ✅ | ✅ | ✅ |
| WebSocket | ✅ | ✅ | ✅ | ✅ |
| Voice Input | ✅ | ❌ | ✅ | ✅ |

**Note:** Voice input requires Web Speech API (Chrome, Edge, Safari only)

## Troubleshooting

### "Connection failed"
- Ensure backend is running on port 8000
- Check `.env` configuration
- Verify firewall settings

### "Microphone not working"
- Grant browser permissions
- Use HTTPS in production
- Check browser compatibility

### "Agent not responding"
- Check backend logs for errors
- Verify LLM API key in backend `.env`
- Test API directly at `http://localhost:8000/docs`

## Production Deployment

See `SETUP_GUIDE.md` for detailed deployment instructions including:
- Docker containerization
- Cloud platform deployment (Vercel, Railway, DigitalOcean)
- Nginx configuration
- Environment variable management
- Security checklist

## Next Steps

1. **Customize Agents**: Modify personalities and specializations
2. **Add Features**: Implement RAG, knowledge bases, tool calling
3. **Enhance UI**: Add custom themes, animations, layouts
4. **Deploy**: Follow production deployment guide
5. **Monitor**: Set up logging and analytics

## Support

For issues:
1. Check browser console for frontend errors
2. Check backend logs for API errors
3. Review `SETUP_GUIDE.md` for common solutions
4. Test individual components at `http://localhost:8000/docs`

---

**Built with ❤️ using React, FastAPI, and LangGraph**
