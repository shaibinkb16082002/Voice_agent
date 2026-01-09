# Voice Agent - Complete Setup Guide

This guide walks you through setting up the entire Voice Agent system with the FastAPI backend and React frontend.

## System Architecture

```
┌─────────────────┐        ┌──────────────────┐        ┌─────────────────┐
│                 │        │                  │        │                 │
│  React Frontend │◄──────►│  FastAPI Server  │◄──────►│  LangGraph Core │
│   (Port 5173)   │        │   (Port 8000)    │        │   Multi-Agent   │
│                 │        │                  │        │   Orchestrator  │
└─────────────────┘        └──────────────────┘        └─────────────────┘
      │                            │                            │
      │                            │                            │
      ▼                            ▼                            ▼
  WebSocket                   REST API                    LLM Services
  Voice Input                 Session Mgmt                (Groq/Gemini)
```

## Quick Start (5 Minutes)

### 1. Install Backend Dependencies

```bash
cd Backend/voice_agent
pip install fastapi uvicorn python-dotenv
pip install langgraph>=0.2.45 langchain-core>=0.3.21 langchain-groq>=0.2.1
```

### 2. Configure Backend Environment

Create `Backend/voice_agent/.env`:
```env
# LLM Configuration
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

### 3. Start Backend Server

```bash
cd Backend/voice_agent
python api_server.py
```

Backend will start on `http://localhost:8000`

### 4. Install Frontend Dependencies

```bash
cd Frontend
npm install
```

### 5. Start Frontend

```bash
npm run dev
```

Frontend will start on `http://localhost:5173`

### 6. Open Browser

Navigate to `http://localhost:5173` and start chatting!

---

## Detailed Setup

### Backend Setup

#### 1. Core Dependencies

```bash
pip install -r Backend/voice_agent/requirements.txt
```

Key packages:
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `langgraph>=0.2.45` - Multi-agent orchestration
- `langchain-groq` - Groq LLM integration
- `python-dotenv` - Environment configuration

#### 2. Environment Configuration

Create `Backend/voice_agent/.env`:

```env
# === LLM Configuration ===
LLM_PROVIDER=groq                    # or gemini
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.3-70b-versatile
GROQ_API_URL=https://api.groq.com/openai/v1/chat/completions

# Alternative: Gemini
# GEMINI_API_KEY=your_key_here
# GEMINI_MODEL=gemini-1.5-flash

# === Agent Configuration ===
MAX_CONVERSATION_HISTORY=10

# === Optional: Audio Features (for voice agent mode) ===
# WHISPER_MODEL=base
# TTS_BACKEND=edge
# PIPER_VOICE=en_US-lessac-medium
```

#### 3. API Keys

**Option 1: Groq (Recommended - Fast & Free)**
- Get API key from: https://console.groq.com/keys
- Models: `llama-3.3-70b-versatile`, `llama-3.1-8b-instant`

**Option 2: Google Gemini**
- Get API key from: https://makersuite.google.com/app/apikey
- Models: `gemini-1.5-flash`, `gemini-1.5-pro`

#### 4. Test Backend

```bash
cd Backend/voice_agent
python api_server.py
```

Visit `http://localhost:8000/docs` to see API documentation.

Test endpoints:
- `GET http://localhost:8000/` - Health check
- `GET http://localhost:8000/agents` - List agents
- `POST http://localhost:8000/chat` - Send message

### Frontend Setup

#### 1. Install Dependencies

```bash
cd Frontend
npm install
```

Installs:
- `react@19` - UI framework
- `vite` - Build tool
- `tailwindcss@4` - Styling
- `lucide-react` - Icons

#### 2. Configure Environment

Create `Frontend/.env`:

```env
# Backend API URL
VITE_API_URL=http://localhost:8000

# WebSocket URL
VITE_WS_URL=ws://localhost:8000
```

For production, update these to your deployed backend URL.

#### 3. Start Development Server

```bash
npm run dev
```

Server starts on `http://localhost:5173` with hot reload.

#### 4. Build for Production

```bash
npm run build
```

Creates optimized build in `Frontend/dist/`.

---

## Agent Configuration

Agents are defined in `Backend/voice_agent/agents/agents.json`:

```json
{
  "receptionist": {
    "name": "Receptionist",
    "emoji": "👋",
    "personality": "friendly",
    "specialization": ["greeting", "routing"],
    "emotions": ["FRIENDLY", "HAPPY"]
  },
  "hr": {
    "name": "HR Representative",
    "emoji": "👔",
    "specialization": ["leave", "payroll", "policies"],
    "emotions": ["PROFESSIONAL", "CALM"]
  }
}
```

System prompts are in `Backend/voice_agent/agents/prompts/`.

---

## Testing the System

### 1. Test Backend API

```bash
# Health check
curl http://localhost:8000/

# List agents
curl http://localhost:8000/agents

# Send message
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello", "session_id": "test"}'
```

### 2. Test Frontend

Open `http://localhost:5173`:

1. **Receptionist Test**: Type "Hi, I need help"
2. **HR Routing**: Type "I need to apply for leave"
3. **IT Routing**: Type "I have a VPN issue"
4. **Customer Care**: Type "I want to give feedback"

### 3. Test Voice Input

1. Click microphone button
2. Allow microphone permissions
3. Speak clearly
4. Click again to stop and send

### 4. Test WebSocket

Open browser console and check for:
```
WebSocket connection established
Agent transfer: receptionist → hr
```

---

## Common Issues

### Backend Issues

**"Module not found: langgraph"**
```bash
pip install langgraph>=0.2.45
```

**"Invalid API key"**
- Check `.env` file exists in `Backend/voice_agent/`
- Verify API key is correct
- Test API key directly on provider website

**"Port 8000 already in use"**
```bash
# Find process
lsof -i :8000  # Mac/Linux
netstat -ano | findstr :8000  # Windows

# Kill process or change port
uvicorn api_server:app --port 8001
```

### Frontend Issues

**"Failed to fetch"**
- Ensure backend is running on port 8000
- Check `.env` configuration
- Verify CORS is enabled (it's enabled by default in api_server.py)

**"WebSocket connection failed"**
- Backend must be running
- Check firewall settings
- Verify WebSocket URL in `.env`

**"Microphone not working"**
- Grant browser permissions
- Use HTTPS in production
- Check browser support (Chrome/Edge recommended)

**Build errors**
```bash
rm -rf node_modules package-lock.json
npm install
```

---

## Production Deployment

### Backend (FastAPI)

**Option 1: Docker**
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY Backend/voice_agent/requirements.txt .
RUN pip install -r requirements.txt
COPY Backend/voice_agent/ .
ENV PYTHONUNBUFFERED=1
CMD ["uvicorn", "api_server:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Option 2: Cloud Platform**
- Deploy to Railway, Render, or DigitalOcean
- Set environment variables
- Use production ASGI server (already using uvicorn)

### Frontend (React)

**Option 1: Vercel/Netlify**
```bash
npm run build
# Deploy dist/ folder
```

**Option 2: Nginx**
```nginx
server {
    listen 80;
    server_name your-domain.com;
    root /var/www/voice-agent;

    location / {
        try_files $uri /index.html;
    }
}
```

**Option 3: Docker**
```dockerfile
FROM node:18-alpine
WORKDIR /app
COPY Frontend/package*.json ./
RUN npm ci
COPY Frontend/ .
RUN npm run build
RUN npm install -g serve
CMD ["serve", "-s", "dist", "-l", "3000"]
```

### Environment Variables

Production `.env` files should use real domains:

Backend `.env`:
```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_production_key
GROQ_MODEL=llama-3.3-70b-versatile
```

Frontend `.env`:
```env
VITE_API_URL=https://api.your-domain.com
VITE_WS_URL=wss://api.your-domain.com
```

---

## Monitoring & Logging

### Backend Logs

```bash
# View logs
tail -f logs/api_server.log

# Debug mode
uvicorn api_server:app --reload --log-level debug
```

### Frontend Logs

Check browser console:
- Network tab for API calls
- Console tab for errors
- Application tab for WebSocket status

---

## Scaling

### Backend Scaling

**Horizontal Scaling**:
- Use Redis for session storage
- Deploy multiple instances behind load balancer
- Update `api_server.py` to use Redis for session management

**Vertical Scaling**:
- Increase worker count: `uvicorn api_server:app --workers 4`
- Use faster LLM models
- Add caching for agent configs

### Frontend Scaling

- Use CDN for static assets
- Enable gzip compression
- Lazy load components
- Implement code splitting

---

## Security Checklist

- [ ] Use HTTPS in production
- [ ] Secure API keys (never commit to git)
- [ ] Enable rate limiting on backend
- [ ] Validate all user inputs
- [ ] Set proper CORS origins (not "*" in production)
- [ ] Use environment-specific configs
- [ ] Implement authentication if needed
- [ ] Monitor for abuse/DoS attacks

---

## Next Steps

1. **Customize Agents**: Edit `agents.json` and add prompts
2. **Add Features**: Implement RAG, MCP tools, knowledge bases
3. **Improve UI**: Customize theme, add animations
4. **Production Deploy**: Follow deployment guides above
5. **Monitor**: Set up logging and analytics

---

## Support

- **Backend Issues**: Check `Backend/voice_agent/` logs
- **Frontend Issues**: Check browser console
- **API Documentation**: Visit `http://localhost:8000/docs`
- **Agent Config**: Review `agents/agents.json`

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      Frontend (React)                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │  Header  │  │  Agent   │  │   Chat   │  │  Voice   │   │
│  │          │  │  Panel   │  │Interface │  │ Controls │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│         │              │             │              │        │
│         └──────────────┴─────────────┴──────────────┘        │
│                          │                                   │
│                    useVoiceAgent Hook                       │
│                          │                                   │
└──────────────────────────┼───────────────────────────────────┘
                           │
                  WebSocket + REST API
                           │
┌──────────────────────────┼───────────────────────────────────┐
│                    FastAPI Server                            │
│  ┌──────────────────────────────────────────────────────┐   │
│  │           Session Management                          │   │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐             │   │
│  │  │ Session │  │ Session │  │ Session │             │   │
│  │  │   1     │  │   2     │  │   3     │             │   │
│  │  └─────────┘  └─────────┘  └─────────┘             │   │
│  └──────────────────────────────────────────────────────┘   │
│                          │                                   │
│              LangGraph Multi-Agent Orchestrator             │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  ┌──────────┐   ┌──────────┐   ┌──────────┐        │   │
│  │  │Receptionist│ │    HR    │   │    IT    │        │   │
│  │  │   Agent   │→│  Agent   │←→│  Agent   │        │   │
│  │  └──────────┘   └──────────┘   └──────────┘        │   │
│  │       ↓              ↓              ↓               │   │
│  │  ┌─────────────────────────────────────────┐       │   │
│  │  │    Conversation History & State         │       │   │
│  │  └─────────────────────────────────────────┘       │   │
│  └──────────────────────────────────────────────────────┘   │
│                          │                                   │
└──────────────────────────┼───────────────────────────────────┘
                           │
                    LLM API (Groq/Gemini)
                           │
                    ┌──────┴──────┐
                    │  LLM Model  │
                    │  (Llama 3.3)│
                    └─────────────┘
```

---

## Summary

You now have a complete Voice Agent system with:
- ✅ FastAPI backend with WebSocket support
- ✅ React frontend with voice input
- ✅ Multi-agent orchestration with LangGraph
- ✅ Real-time agent transfers
- ✅ Beautiful dark theme UI
- ✅ Production-ready architecture

Start the backend, start the frontend, and begin chatting with your AI agents!
