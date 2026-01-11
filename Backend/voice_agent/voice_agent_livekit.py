"""
LiveKit Multi-Agent Voice System

Standard LiveKit implementation with OpenAI plugins.
Uses LangGraph multi-agent orchestration for intelligent routing.

Features:
- WebRTC-based voice communication via LiveKit
- OpenAI STT (Whisper) and TTS
- Multi-agent routing (Receptionist, HR, IT, Customer Care)
- Full-duplex with interruption handling

Usage:
    python voice_agent_livekit.py dev    # Development mode
    python voice_agent_livekit.py start  # Production mode
    python voice_agent_livekit.py test   # Test LangGraph only

Prerequisites:
    1. LiveKit server running (cloud or self-hosted)
    2. Environment variables set in .env:
       - LIVEKIT_URL=wss://your-server.livekit.cloud
       - LIVEKIT_API_KEY=your_key
       - LIVEKIT_API_SECRET=your_secret
       - OPENAI_API_KEY=your_openai_key
    3. Dependencies: livekit, livekit-agents, livekit-plugins-openai, livekit-plugins-silero
"""
import asyncio
import logging
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Pre-import LiveKit plugins on main thread (required for plugin registration)
try:
    from livekit.plugins import silero
    # Configure VAD
    SILERO_VAD = silero.VAD.load(
        min_speech_duration=0.1,
        min_silence_duration=0.5,
        padding_duration=0.1,
        activation_threshold=0.3,
    )
    logger.info("Silero VAD loaded")
except ImportError as e:
    logger.warning(f"Silero plugin not available: {e}")
    SILERO_VAD = None

try:
    from livekit.plugins import openai as openai_plugin
    logger.info("OpenAI plugin loaded")
except ImportError:
    openai_plugin = None
    logger.warning("OpenAI plugin not available - install with: pip install livekit-plugins-openai")


def check_dependencies():
    """Check if required dependencies are installed"""
    missing = []

    try:
        import livekit
    except ImportError:
        missing.append("livekit")

    try:
        import livekit.agents
    except ImportError:
        missing.append("livekit-agents")

    try:
        from livekit.plugins import silero
    except ImportError:
        missing.append("livekit-plugins-silero")

    try:
        from livekit.plugins import openai
    except ImportError:
        missing.append("livekit-plugins-openai")

    if missing:
        print("\n" + "=" * 60)
        print("  MISSING DEPENDENCIES")
        print("=" * 60)
        print(f"\nThe following packages are required:\n")
        for pkg in missing:
            print(f"  - {pkg}")
        print(f"\nInstall with:")
        print(f"  pip install {' '.join(missing)}")
        print("=" * 60 + "\n")
        return False

    return True


def check_configuration():
    """Check if LiveKit and OpenAI are configured"""
    from livekit_integration.config import get_livekit_config

    config = get_livekit_config()

    if not config.url:
        print("\n" + "=" * 60)
        print("  LIVEKIT NOT CONFIGURED")
        print("=" * 60)
        print("\nPlease set the following environment variables:\n")
        print("  LIVEKIT_URL=wss://your-server.livekit.cloud")
        print("  LIVEKIT_API_KEY=your_api_key")
        print("  LIVEKIT_API_SECRET=your_api_secret")
        print("\nOr add them to your .env file.")
        print("=" * 60 + "\n")
        return False

    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not openai_key:
        print("\n" + "=" * 60)
        print("  OPENAI_API_KEY NOT SET")
        print("=" * 60)
        print("\nPlease set OPENAI_API_KEY in your .env file")
        print("LiveKit requires OpenAI for STT and TTS.")
        print("=" * 60 + "\n")
        return False

    return True


async def entrypoint(ctx):
    """LiveKit agents framework entry point - using standard Agent + Session"""
    from livekit.agents.voice import Agent, AgentSession
    from livekit.plugins import openai
    from livekit_integration.langgraph_llm import create_langgraph_llm

    room_name = ctx.room.name if ctx.room else "unknown"
    logger.info("=" * 60)
    logger.info(f"  NEW SESSION: {room_name}")
    logger.info("  LANGGRAPH MULTI-AGENT VOICE SYSTEM (LiveKit)")
    logger.info("=" * 60)

    # Create LangGraph orchestrator
    langgraph_llm = create_langgraph_llm()
    logger.info(f"Created new orchestrator for room: {room_name}")

    # Connect to room
    await ctx.connect()

    # Create agent with greeting instruction
    agent = Agent(
        instructions="Start the conversation by greeting the user with 'Hello! How can I help you today?'"
    )

    # Create session with all plugins
    session = AgentSession(
        vad=SILERO_VAD,
        stt=openai.STT(),
        llm=langgraph_llm,
        tts=openai.TTS(voice="shimmer"),
        allow_interruptions=True
    )

    # Start session
    await session.start(agent, room=ctx.room)

    logger.info(f"Voice Agent started in room: {ctx.room.name}")
    logger.info("-" * 60)

    # CRITICAL: Explicitly trigger the first LLM call to generate greeting
    # AgentSession doesn't automatically call the LLM - we must trigger it
    await asyncio.sleep(1)  # Brief delay for connection to stabilize
    logger.info("Generating initial greeting via LLM...")
    await session.generate_reply(
        user_input="",  # Empty input triggers greeting from instructions
        allow_interruptions=True
    )
    logger.info("Greeting generation triggered - TTS should play and session will unpause")

    # Handle room events
    @ctx.room.on("participant_disconnected")
    def on_participant_disconnected(participant):
        logger.info(f"Participant disconnected: {participant.identity}")
        langgraph_llm.reset()

    # Keep session alive
    await session.drain()


async def request_fnc(request) -> None:
    """Auto-accept all room join requests"""
    logger.info(f"[JOB] Received job request for room: {request.room.name}")
    await request.accept()
    logger.info(f"[JOB] Job accepted for room: {request.room.name}")


def run_dev_mode():
    """Run in development mode"""
    try:
        from livekit.agents import cli, WorkerOptions
        from livekit_integration.config import get_livekit_config

        config = get_livekit_config()

        worker_opts = WorkerOptions(
            entrypoint_fnc=entrypoint,
            request_fnc=request_fnc,
            ws_url=config.url,
            api_key=config.api_key,
            api_secret=config.api_secret,
        )

        print(f"Connecting to: {config.url}")
        print(f"Agent will auto-join any room when participants connect")
        cli.run_app(worker_opts)
    except ImportError as e:
        print(f"livekit-agents not installed or import error: {e}")
        sys.exit(1)


def run_production_mode():
    """Run in production mode"""
    try:
        from livekit.agents import cli, WorkerOptions
        from livekit_integration.config import get_livekit_config

        config = get_livekit_config()

        worker_opts = WorkerOptions(
            entrypoint_fnc=entrypoint,
            ws_url=config.url,
            api_key=config.api_key,
            api_secret=config.api_secret,
            agent_name="multi-agent-voice-assistant"
        )

        cli.run_app(worker_opts)
    except ImportError as e:
        print(f"livekit-agents not installed or import error: {e}")
        sys.exit(1)


def print_banner():
    """Print startup banner"""
    print("""
============================================================
     LANGGRAPH MULTI-AGENT VOICE SYSTEM (LiveKit)
============================================================

  Production-ready WebRTC voice agent with intelligent routing

  Agents:
    * Receptionist - Greets and routes your request
    * HR Agent - Leave, policies, payroll
    * IT Support - Tickets, VPN, technical issues
    * Customer Care - General inquiries, feedback

  Features:
    - WebRTC full-duplex communication
    - OpenAI Whisper STT & TTS
    - Interruption handling
    - Multi-platform (web, mobile, phone)

============================================================
""")


def main():
    """Main entry point"""
    print_banner()

    # Parse command line arguments
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python voice_agent_livekit.py dev      # Development mode")
        print("  python voice_agent_livekit.py start    # Production mode")
        print("  python voice_agent_livekit.py test     # Test LangGraph only")
        print("  python voice_agent_livekit.py setup    # Show setup instructions")
        print()
        sys.exit(0)

    command = sys.argv[1].lower()

    if command == "setup":
        from livekit_integration.config import print_setup_instructions
        print_setup_instructions()
        sys.exit(0)

    if command == "test":
        # Test mode - just test LangGraph without LiveKit
        print("\nTesting LangGraph orchestrator (no LiveKit)...\n")

        from langgraph_core import create_orchestrator

        orchestrator = create_orchestrator()

        test_messages = [
            "Hello",
            "I want to apply for leave",
            "My VPN is not working",
            "I want to give feedback"
        ]

        for msg in test_messages:
            print(f"User: {msg}")
            result = orchestrator.process_turn(msg)
            print(f"Agent [{result['current_agent']}] ({result['emotion']}): {result['response']}")
            print()

        print("Test completed successfully!")
        sys.exit(0)

    # Check dependencies for dev/start modes
    if not check_dependencies():
        sys.exit(1)

    if not check_configuration():
        sys.exit(1)

    if command == "dev":
        print("\nStarting in development mode...")
        print("Auto-reload enabled. Press Ctrl+C to stop.\n")
        run_dev_mode()

    elif command == "start":
        print("\nStarting in production mode...")
        run_production_mode()

    else:
        print(f"Unknown command: {command}")
        print("Use 'dev', 'start', 'test', or 'setup'")
        sys.exit(1)


if __name__ == "__main__":
    main()
