"""
LiveKit Voice Agent with LangGraph Multi-Agent Orchestration

Integrates LiveKit's VoicePipelineAgent with the LangGraph multi-agent system.
Provides WebRTC-based voice communication for web, mobile, and phone clients.

Features:
- Full-duplex voice communication
- Interruption handling
- Multi-agent routing (Receptionist, HR, IT, Customer Care)
- Conversation history preservation
- Emotion-based TTS
"""
import asyncio
import logging
from typing import Optional, Callable, Any

# LangGraph core
from langgraph_core import MultiAgentOrchestrator, create_orchestrator

# Configuration
from .config import LiveKitConfig, get_livekit_config

logger = logging.getLogger(__name__)


class LangGraphLLMAdapter:
    """Adapter to use LangGraph orchestrator as an LLM in LiveKit

    This adapter wraps the MultiAgentOrchestrator to provide an LLM-like
    interface that LiveKit's VoicePipelineAgent expects.
    """

    def __init__(self, orchestrator: Optional[MultiAgentOrchestrator] = None):
        """Initialize the adapter

        Args:
            orchestrator: Optional pre-configured orchestrator
        """
        self.orchestrator = orchestrator or create_orchestrator()
        self._last_emotion = "friendly"
        self._last_agent = "receptionist"

    async def generate(self, user_text: str) -> str:
        """Generate response using LangGraph orchestrator

        Args:
            user_text: Transcribed user speech

        Returns:
            Agent response text
        """
        # Process through LangGraph (synchronous, wrapped in async)
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            self.orchestrator.process_turn,
            user_text
        )

        # Store metadata for TTS
        self._last_emotion = result.get("emotion", "friendly")
        self._last_agent = result.get("current_agent", "receptionist")

        response = result.get("response", "")

        # Log agent activity
        logger.info(f"Agent [{self._last_agent}] ({self._last_emotion}): {response[:50]}...")

        return response

    def get_last_emotion(self) -> str:
        """Get emotion from last response for TTS"""
        return self._last_emotion

    def get_last_agent(self) -> str:
        """Get which agent responded"""
        return self._last_agent

    def reset(self):
        """Reset conversation state"""
        self.orchestrator.reset_session()
        self._last_emotion = "friendly"
        self._last_agent = "receptionist"


class LiveKitVoiceAgent:
    """LiveKit Voice Agent with LangGraph multi-agent system

    This is a high-level wrapper that manages the LiveKit agent lifecycle
    and integrates with the LangGraph orchestrator.
    """

    def __init__(self, config: Optional[LiveKitConfig] = None):
        """Initialize the LiveKit voice agent

        Args:
            config: LiveKit configuration (uses env vars if None)
        """
        self.config = config or get_livekit_config()
        self.orchestrator = create_orchestrator()
        self.llm_adapter = LangGraphLLMAdapter(self.orchestrator)

        self._running = False
        self._room = None
        self._agent = None

    async def connect(self, room_name: Optional[str] = None):
        """Connect to LiveKit room

        Args:
            room_name: Optional room name override
        """
        try:
            from livekit import rtc
            from livekit.agents import JobContext

            room_name = room_name or self.config.room_name

            logger.info(f"Connecting to LiveKit room: {room_name}")
            logger.info(f"Server: {self.config.url}")

            # Create room connection
            self._room = rtc.Room()

            # Connect to room
            await self._room.connect(
                self.config.url,
                self.config.api_key,
                room_name=room_name
            )

            logger.info(f"Connected to room: {room_name}")
            self._running = True

        except ImportError:
            logger.error("LiveKit SDK not installed. Run: pip install livekit livekit-agents")
            raise
        except Exception as e:
            logger.error(f"Failed to connect to LiveKit: {e}")
            raise

    async def start_voice_pipeline(self):
        """Start the voice pipeline with STT -> LangGraph -> TTS"""
        try:
            from livekit.agents import VoicePipelineAgent
            from livekit.plugins import silero

            # Create voice pipeline
            self._agent = VoicePipelineAgent(
                vad=silero.VAD.load(
                    threshold=self.config.vad_threshold,
                    min_silence_duration=self.config.min_silence_duration_ms / 1000,
                    speech_pad_ms=self.config.speech_pad_ms
                ),
                stt=self._create_stt(),
                llm=self.llm_adapter,
                tts=self._create_tts()
            )

            # Start agent
            self._agent.start(self._room)
            logger.info("Voice pipeline started")

            # Keep running
            while self._running:
                await asyncio.sleep(0.1)

        except ImportError as e:
            logger.error(f"Missing LiveKit plugin: {e}")
            logger.error("Install required plugins: pip install livekit-plugins-silero")
            raise
        except Exception as e:
            logger.error(f"Voice pipeline error: {e}")
            raise

    def _create_stt(self):
        """Create STT plugin

        Returns configured STT plugin (OpenAI Whisper or custom)
        """
        try:
            # Try to use custom Faster Whisper plugin
            from .plugins.faster_whisper_stt import FasterWhisperSTT
            return FasterWhisperSTT()
        except ImportError:
            pass

        try:
            # Fall back to OpenAI Whisper
            from livekit.plugins import openai
            return openai.STT(model="whisper-1")
        except ImportError:
            pass

        try:
            # Fall back to Deepgram
            from livekit.plugins import deepgram
            return deepgram.STT()
        except ImportError:
            pass

        raise ImportError("No STT plugin available. Install livekit-plugins-openai or livekit-plugins-deepgram")

    def _create_tts(self):
        """Create TTS plugin

        Returns configured TTS plugin with emotion support
        """
        try:
            # Try to use custom emotion-aware TTS
            from .plugins.emotion_tts import EmotionTTS
            return EmotionTTS(llm_adapter=self.llm_adapter)
        except ImportError:
            pass

        try:
            # Fall back to OpenAI TTS
            from livekit.plugins import openai
            return openai.TTS(voice="shimmer")
        except ImportError:
            pass

        try:
            # Fall back to ElevenLabs
            from livekit.plugins import elevenlabs
            return elevenlabs.TTS()
        except ImportError:
            pass

        raise ImportError("No TTS plugin available. Install livekit-plugins-openai or livekit-plugins-elevenlabs")

    async def disconnect(self):
        """Disconnect from LiveKit room"""
        self._running = False

        if self._agent:
            await self._agent.close()

        if self._room:
            await self._room.disconnect()

        logger.info("Disconnected from LiveKit")

    def reset_conversation(self):
        """Reset conversation state"""
        self.llm_adapter.reset()
        logger.info("Conversation reset")


async def create_livekit_agent(config: Optional[LiveKitConfig] = None) -> LiveKitVoiceAgent:
    """Factory function to create and configure a LiveKit agent

    Args:
        config: Optional LiveKit configuration

    Returns:
        Configured LiveKitVoiceAgent
    """
    agent = LiveKitVoiceAgent(config)
    return agent


# Entry point for LiveKit agents framework
async def entrypoint(ctx):
    """LiveKit agents framework entry point

    This function is called by the LiveKit agents CLI:
        python -m livekit.agents dev voice_agent_livekit:entrypoint

    Args:
        ctx: JobContext from LiveKit agents framework
    """
    from livekit.agents import VoicePipelineAgent
    from livekit.plugins import silero

    logger.info("Starting LiveKit multi-agent voice system")

    # Create orchestrator
    orchestrator = create_orchestrator()
    llm_adapter = LangGraphLLMAdapter(orchestrator)

    # Get configuration
    config = get_livekit_config()

    # Create voice pipeline
    agent = VoicePipelineAgent(
        vad=silero.VAD.load(),
        stt=_get_default_stt(),
        llm=llm_adapter,
        tts=_get_default_tts()
    )

    # Connect and start
    await ctx.connect()
    agent.start(ctx.room)

    logger.info(f"Agent started in room: {ctx.room.name}")
    logger.info("Available agents: Receptionist, HR, IT Support, Customer Care")

    # Log participant events
    @ctx.room.on("participant_connected")
    def on_participant_connected(participant):
        logger.info(f"Participant connected: {participant.identity}")

    @ctx.room.on("participant_disconnected")
    def on_participant_disconnected(participant):
        logger.info(f"Participant disconnected: {participant.identity}")
        # Reset conversation when user disconnects
        llm_adapter.reset()


def _get_default_stt():
    """Get default STT plugin"""
    try:
        from livekit.plugins import openai
        return openai.STT(model="whisper-1")
    except ImportError:
        try:
            from livekit.plugins import deepgram
            return deepgram.STT()
        except ImportError:
            raise ImportError("No STT plugin available")


def _get_default_tts():
    """Get default TTS plugin"""
    try:
        from livekit.plugins import openai
        return openai.TTS(voice="shimmer")
    except ImportError:
        try:
            from livekit.plugins import elevenlabs
            return elevenlabs.TTS()
        except ImportError:
            raise ImportError("No TTS plugin available")
