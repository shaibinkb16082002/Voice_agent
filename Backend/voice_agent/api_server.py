"""
FastAPI server to expose the LangGraph Voice Agent as REST API

Voice communication is handled via LiveKit WebRTC (see voice_agent_livekit.py)
WebSocket endpoint has been commented out - using LiveKit for real-time voice
"""
import os
import asyncio
import json
import httpx
from typing import Optional, List, Dict, Any
from datetime import datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel
from dotenv import load_dotenv
import uvicorn

load_dotenv(override=True)

# Import the LangGraph orchestrator
from langgraph_core import MultiAgentOrchestrator
from agents.manager import load_agents, list_agents


# Request/Response Models
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default"


class ChatResponse(BaseModel):
    response: str
    emotion: str
    current_agent: str
    agent_emoji: str
    should_continue: bool
    metadata: Dict[str, Any]
    timestamp: str


class AgentInfo(BaseModel):
    id: str
    name: str
    description: str
    emoji: str
    personality: str
    specialization: List[str]
    emotions: List[str]


class SessionInfo(BaseModel):
    session_id: str
    current_agent: str
    turn_count: int
    history_length: int


# Session management
sessions: Dict[str, MultiAgentOrchestrator] = {}
connected_websockets: Dict[str, List[WebSocket]] = {}


def get_or_create_session(session_id: str) -> MultiAgentOrchestrator:
    """Get existing session or create a new one"""
    if session_id not in sessions:
        sessions[session_id] = MultiAgentOrchestrator()
    return sessions[session_id]


def get_agent_emoji(agent_id: str) -> str:
    """Get emoji for agent"""
    emoji_map = {
        "receptionist": "👋",
        "hr": "👔",
        "it_support": "💻",
        "customer_care": "🤝",
        "mia": "💕",
        "professional": "💼",
        "technical": "🔬"
    }
    return emoji_map.get(agent_id, "🤖")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    print("Starting Voice Agent API Server...")
    load_agents()
    yield
    print("Shutting down Voice Agent API Server...")
    sessions.clear()


# Create FastAPI app
app = FastAPI(
    title="Voice Agent API",
    description="REST and WebSocket API for the LangGraph Multi-Agent Voice System",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# REST Endpoints
@app.get("/")
async def root():
    """Health check endpoint"""
    return {"status": "ok", "service": "Voice Agent API", "version": "1.0.0"}


@app.get("/agents", response_model=List[AgentInfo])
async def get_agents():
    """Get all available agents and their configurations"""
    try:
        agents_list = list_agents()
        result = []
        for agent_data in agents_list:
            result.append(AgentInfo(
                id=agent_data.get("id", "unknown"),
                name=agent_data.get("name", "Unknown"),
                description=agent_data.get("description", ""),
                emoji=agent_data.get("emoji", get_agent_emoji(agent_data.get("id", "unknown"))),
                personality=agent_data.get("personality", "professional"),
                specialization=agent_data.get("specialization", []),
                emotions=agent_data.get("emotions", ["NEUTRAL"])
            ))
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Send a message and get a response from the voice agent"""
    try:
        orchestrator = get_or_create_session(request.session_id)

        # Process the message through LangGraph
        result = orchestrator.process_turn(request.message)

        current_agent = result.get("current_agent", "receptionist")

        return ChatResponse(
            response=result.get("response", ""),
            emotion=result.get("emotion", "NEUTRAL"),
            current_agent=current_agent,
            agent_emoji=get_agent_emoji(current_agent),
            should_continue=result.get("should_continue", True),
            metadata=result.get("metadata", {}),
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/session/{session_id}", response_model=SessionInfo)
async def get_session(session_id: str):
    """Get session information"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    orchestrator = sessions[session_id]
    history = orchestrator.get_conversation_history()

    return SessionInfo(
        session_id=session_id,
        current_agent=orchestrator.get_current_agent(),
        turn_count=len([h for h in history if h.get("role") == "user"]),
        history_length=len(history)
    )


@app.get("/session/{session_id}/history")
async def get_history(session_id: str):
    """Get conversation history for a session"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    orchestrator = sessions[session_id]
    return {"history": orchestrator.get_conversation_history()}


@app.post("/session/{session_id}/reset")
async def reset_session(session_id: str):
    """Reset a session"""
    if session_id in sessions:
        sessions[session_id].reset_session()
    return {"status": "ok", "message": f"Session {session_id} reset"}


@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """Delete a session"""
    if session_id in sessions:
        del sessions[session_id]
    return {"status": "ok", "message": f"Session {session_id} deleted"}


class SetAgentRequest(BaseModel):
    agent_id: str


@app.post("/session/{session_id}/agent")
async def set_agent(session_id: str, request: SetAgentRequest):
    """Set the current agent for a session"""
    valid_agents = ["receptionist", "hr", "it_support", "customer_care"]
    if request.agent_id not in valid_agents:
        raise HTTPException(status_code=400, detail=f"Invalid agent_id. Must be one of: {valid_agents}")

    orchestrator = get_or_create_session(session_id)
    orchestrator.set_current_agent(request.agent_id)

    return {
        "status": "ok",
        "current_agent": request.agent_id,
        "agent_emoji": get_agent_emoji(request.agent_id)
    }


# TTS Proxy endpoint to avoid CORS issues
class TTSRequest(BaseModel):
    text: str
    emotion: str = "friendly"


@app.post("/tts")
async def tts_proxy(request: TTSRequest):
    """Proxy TTS requests to custom TTS API to avoid CORS issues"""
    # Base URL without trailing slash
    tts_base = os.getenv("CUSTOM_TTS_API_URL", "https://ai.arttechgroup.com:7777/tts/").rstrip("/")
    # Use the emotion-based synthesis endpoint
    tts_url = f"{tts_base}/synthesize-emotion"

    try:
        async with httpx.AsyncClient(timeout=30.0, verify=False, follow_redirects=True) as client:
            print(f"[TTS] Calling {tts_url} with text: {request.text[:50]}...")
            # API expects application/x-www-form-urlencoded, not JSON
            response = await client.post(
                tts_url,
                data={"text": request.text, "emotion": request.emotion}
            )
            print(f"[TTS] Response status: {response.status_code}")

            if response.status_code == 200:
                # Check if response is JSON (contains audio URL) or direct audio
                content_type = response.headers.get("content-type", "")
                if "application/json" in content_type:
                    # API returns JSON with audio data or URL
                    result = response.json()
                    print(f"[TTS] JSON response: {list(result.keys()) if isinstance(result, dict) else 'not dict'}")
                    # If it contains base64 audio or URL, handle accordingly
                    if isinstance(result, dict):
                        if "audio" in result:
                            # Base64 encoded audio
                            import base64
                            audio_data = base64.b64decode(result["audio"])
                            return Response(
                                content=audio_data,
                                media_type="audio/wav",
                                headers={"Content-Disposition": "inline; filename=speech.wav"}
                            )
                        elif "url" in result:
                            # Audio URL - fetch it
                            audio_response = await client.get(result["url"])
                            return Response(
                                content=audio_response.content,
                                media_type="audio/wav",
                                headers={"Content-Disposition": "inline; filename=speech.wav"}
                            )
                    # Return raw JSON if we can't parse it
                    return Response(content=response.content, media_type="application/json")
                else:
                    # Direct audio response
                    return Response(
                        content=response.content,
                        media_type=content_type or "audio/wav",
                        headers={"Content-Disposition": "inline; filename=speech.wav"}
                    )
            else:
                print(f"[TTS] API error: {response.status_code}")
                print(f"[TTS] Response body: {response.text[:200]}")
                raise HTTPException(status_code=response.status_code, detail="TTS API error")

    except httpx.TimeoutException:
        print("[TTS] Request timeout")
        raise HTTPException(status_code=504, detail="TTS request timeout")
    except Exception as e:
        print(f"[TTS] Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# STT endpoint for Silero VAD audio transcription
@app.post("/stt")
async def stt_transcribe(audio: UploadFile = File(...)):
    """Transcribe audio using Whisper STT"""
    import tempfile
    from services import stt

    try:
        # Save uploaded file to temp location
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            content = await audio.read()
            tmp.write(content)
            tmp_path = tmp.name

        print(f"[STT] Transcribing audio file: {len(content)} bytes")

        # Transcribe using existing STT service
        result = stt.transcribe_file(tmp_path)
        transcript = result.get("text", "") if isinstance(result, dict) else str(result)

        # Cleanup temp file
        import os as os_module
        os_module.unlink(tmp_path)

        print(f"[STT] Transcript: {transcript[:50]}..." if transcript else "[STT] No transcript")

        return {"transcript": transcript, "text": transcript, "status": "ok"}

    except Exception as e:
        print(f"[STT] Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time voice agent communication"""
    await websocket.accept()

    # Track connection
    if session_id not in connected_websockets:
        connected_websockets[session_id] = []
    connected_websockets[session_id].append(websocket)

    orchestrator = get_or_create_session(session_id)

    try:
        # Send initial connection message
        await websocket.send_json({
            "type": "connected",
            "session_id": session_id,
            "current_agent": "receptionist",
            "agent_emoji": "👋",
            "message": "Connected to Voice Agent"
        })

        while True:
            # Receive message
            data = await websocket.receive_text()
            message_data = json.loads(data)

            if message_data.get("type") == "message":
                user_message = message_data.get("content", "")

                # Process through LangGraph
                result = orchestrator.process_turn(user_message)
                current_agent = result.get("current_agent", "receptionist")

                # Send response
                await websocket.send_json({
                    "type": "response",
                    "response": result.get("response", ""),
                    "emotion": result.get("emotion", "NEUTRAL"),
                    "current_agent": current_agent,
                    "agent_emoji": get_agent_emoji(current_agent),
                    "should_continue": result.get("should_continue", True),
                    "metadata": result.get("metadata", {}),
                    "timestamp": datetime.now().isoformat()
                })

                # Check for agent transfer
                metadata = result.get("metadata", {})
                if metadata.get("previous_agent") and metadata.get("previous_agent") != current_agent:
                    await websocket.send_json({
                        "type": "agent_transfer",
                        "from_agent": metadata.get("previous_agent"),
                        "to_agent": current_agent,
                        "reason": metadata.get("transfer_reason", "Intent matched specialist")
                    })

            elif message_data.get("type") == "ping":
                await websocket.send_json({"type": "pong"})

            elif message_data.get("type") == "reset":
                orchestrator.reset_session()
                await websocket.send_json({
                    "type": "session_reset",
                    "current_agent": "receptionist",
                    "agent_emoji": "👋"
                })

    except WebSocketDisconnect:
        # Remove from tracked connections
        if session_id in connected_websockets:
            connected_websockets[session_id].remove(websocket)
            if not connected_websockets[session_id]:
                del connected_websockets[session_id]
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "message": str(e)
        })


# LiveKit Token endpoint
class LiveKitTokenRequest(BaseModel):
    identity: str = "user"
    room_name: str = "voice-agent-room"


class LiveKitTokenResponse(BaseModel):
    token: str
    url: str
    room_name: str


@app.post("/livekit/token", response_model=LiveKitTokenResponse)
async def get_livekit_token(request: LiveKitTokenRequest):
    """Get a LiveKit room token for WebRTC voice connection"""
    try:
        from livekit import api

        livekit_url = os.getenv("LIVEKIT_URL", "")
        api_key = os.getenv("LIVEKIT_API_KEY", "")
        api_secret = os.getenv("LIVEKIT_API_SECRET", "")

        if not livekit_url or not api_key or not api_secret:
            raise HTTPException(
                status_code=500,
                detail="LiveKit not configured. Set LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET"
            )

        # Create access token
        token = api.AccessToken(api_key, api_secret) \
            .with_identity(request.identity) \
            .with_grants(api.VideoGrants(
                room_join=True,
                room=request.room_name
            )) \
            .to_jwt()

        return LiveKitTokenResponse(
            token=token,
            url=livekit_url,
            room_name=request.room_name
        )

    except ImportError:
        raise HTTPException(status_code=500, detail="LiveKit SDK not installed")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/livekit/status")
async def get_livekit_status():
    """Check if LiveKit is configured and agent is running"""
    livekit_url = os.getenv("LIVEKIT_URL", "")
    api_key = os.getenv("LIVEKIT_API_KEY", "")

    return {
        "configured": bool(livekit_url and api_key),
        "url": livekit_url if livekit_url else None,
        "room_name": os.getenv("LIVEKIT_ROOM_NAME", "voice-agent-room")
    }


class DispatchAgentRequest(BaseModel):
    room_name: str = "voice-agent-room"
    agent_name: str = "multi-agent-voice-assistant"


@app.post("/livekit/dispatch")
async def dispatch_agent(request: DispatchAgentRequest):
    """Dispatch an agent to a room

    For local development with LiveKit Cloud, we spawn the agent directly
    instead of using dispatch (which requires cloud-deployed agents).
    """
    try:
        livekit_url = os.getenv("LIVEKIT_URL", "")
        api_key = os.getenv("LIVEKIT_API_KEY", "")
        api_secret = os.getenv("LIVEKIT_API_SECRET", "")

        if not all([livekit_url, api_key, api_secret]):
            raise HTTPException(status_code=500, detail="LiveKit not configured")

        # For local development with cloud LiveKit, spawn agent directly
        print(f"[LiveKit] Spawning agent for room: {request.room_name}")

        # Import and run agent connection in background
        import asyncio
        asyncio.create_task(_spawn_agent_for_room(request.room_name))

        return {
            "status": "ok",
            "room_name": request.room_name,
            "agent_name": request.agent_name,
            "dispatch_id": "direct-spawn"
        }

    except Exception as e:
        print(f"[LiveKit] Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _spawn_agent_for_room(room_name: str):
    """Spawn an agent directly in a room (for local dev with LiveKit Cloud)"""
    try:
        from voice_agent_livekit import entrypoint
        from livekit.agents import JobContext, JobRequest
        from livekit import rtc

        # Create a mock context to run the entrypoint
        # This simulates what the worker would do, but run directly
        print(f"[LiveKit] Starting direct agent spawn for room: {room_name}")

        livekit_url = os.getenv("LIVEKIT_URL", "")
        api_key = os.getenv("LIVEKIT_API_KEY", "")
        api_secret = os.getenv("LIVEKIT_API_SECRET", "")

        # Create room instance
        room = rtc.Room()

        # Connect to room with agent identity
        token_url = livekit_url.replace("wss://", "https://").replace("ws://", "http://")
        from livekit import api as livekit_api

        # Generate token for agent
        token = livekit_api.AccessToken(api_key, api_secret) \
            .with_identity(f"agent-{room_name}") \
            .with_name("Voice Agent") \
            .with_grants(livekit_api.VideoGrants(
                room_join=True,
                room=room_name,
            )).to_jwt()

        # Connect to room
        await room.connect(livekit_url, token)
        print(f"[LiveKit] Agent connected to room: {room_name}")

        # Create a simple context object
        class SimpleContext:
            def __init__(self, room):
                self.room = room

            async def connect(self):
                pass  # Already connected

        ctx = SimpleContext(room)

        # Run the entrypoint
        await entrypoint(ctx)

    except Exception as e:
        print(f"[LiveKit] Error spawning agent: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    uvicorn.run(
        app,  # Changed from "api_server:app" to app object directly
        host="0.0.0.0",
        port=8000,
        reload=False  # Disabled reload to fix route registration issue
    )
