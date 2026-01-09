"""
LiveKit Multi-Agent Voice System

Production-ready WebRTC voice agent using LiveKit infrastructure.
Integrates with LangGraph multi-agent orchestration.

Features:
- WebRTC-based voice communication
- Full-duplex with interruption handling
- Multi-platform (web, mobile, phone via SIP)
- Multi-agent routing (Receptionist, HR, IT, Customer Care)
- Emotion-based TTS
- Conversation history preservation

Usage:
    # Development mode (auto-reload):
    python voice_agent_livekit.py dev

    # Connect to specific room:
    python voice_agent_livekit.py connect --room my-room

    # Production mode:
    python voice_agent_livekit.py start

Prerequisites:
    1. LiveKit server running (cloud or self-hosted)
    2. Environment variables set:
       - LIVEKIT_URL=wss://your-server.livekit.cloud
       - LIVEKIT_API_KEY=your_key
       - LIVEKIT_API_SECRET=your_secret
    3. Dependencies installed:
       pip install livekit livekit-agents livekit-plugins-silero

See livekit_integration/config.py for setup instructions.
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

    if missing:
        print("\n" + "=" * 60)
        print("  MISSING DEPENDENCIES")
        print("=" * 60)
        print(f"\nThe following packages are required:\n")
        for pkg in missing:
            print(f"  - {pkg}")
        print(f"\nInstall with:")
        print(f"  pip install {' '.join(missing)}")
        print("\nFor full functionality, also install:")
        print("  pip install livekit-plugins-openai  # For OpenAI STT/TTS")
        print("  pip install livekit-plugins-deepgram  # Alternative STT")
        print("  pip install livekit-plugins-elevenlabs  # Alternative TTS")
        print("=" * 60 + "\n")
        return False

    return True


def check_configuration():
    """Check if LiveKit is configured"""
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
        print("\nFor local development, run LiveKit server with Docker:")
        print("  docker run -d -p 7880:7880 -p 7881:7881/udp \\")
        print("    livekit/livekit-server --dev")
        print("\nThen set:")
        print("  LIVEKIT_URL=ws://localhost:7880")
        print("  LIVEKIT_API_KEY=devkey")
        print("  LIVEKIT_API_SECRET=secret")
        print("=" * 60 + "\n")
        return False

    return True


async def entrypoint(ctx):
    """LiveKit agents framework entry point

    This function is called by the LiveKit agents CLI.

    Args:
        ctx: JobContext from LiveKit agents framework
    """
    from livekit.agents import VoicePipelineAgent
    from livekit.plugins import silero

    # Import our components
    from langgraph_core import create_orchestrator
    from livekit_integration.agent import LangGraphLLMAdapter
    from livekit_integration.config import get_livekit_config

    logger.info("=" * 60)
    logger.info("  LANGGRAPH MULTI-AGENT VOICE SYSTEM (LiveKit)")
    logger.info("=" * 60)

    # Create orchestrator and adapter
    orchestrator = create_orchestrator()
    llm_adapter = LangGraphLLMAdapter(orchestrator)

    # Get STT plugin
    stt_plugin = _get_stt_plugin()

    # Get TTS plugin
    tts_plugin = _get_tts_plugin(llm_adapter)

    # Create voice pipeline
    agent = VoicePipelineAgent(
        vad=silero.VAD.load(),
        stt=stt_plugin,
        llm=llm_adapter,
        tts=tts_plugin
    )

    # Connect to room
    await ctx.connect()

    # Start agent
    agent.start(ctx.room)

    logger.info(f"Agent started in room: {ctx.room.name}")
    logger.info("Available agents:")
    logger.info("  - Receptionist (entry point)")
    logger.info("  - HR Agent (leave, policies, payroll)")
    logger.info("  - IT Support (tickets, VPN, tech issues)")
    logger.info("  - Customer Care (general inquiries)")
    logger.info("-" * 60)

    # Handle room events
    @ctx.room.on("participant_connected")
    def on_participant_connected(participant):
        logger.info(f"Participant connected: {participant.identity}")

    @ctx.room.on("participant_disconnected")
    def on_participant_disconnected(participant):
        logger.info(f"Participant disconnected: {participant.identity}")
        # Reset conversation for new user
        llm_adapter.reset()
        logger.info("Conversation reset for next user")


def _get_stt_plugin():
    """Get best available STT plugin"""
    # Try OpenAI Whisper first
    try:
        from livekit.plugins import openai
        logger.info("Using OpenAI Whisper STT")
        return openai.STT(model="whisper-1")
    except ImportError:
        pass

    # Try Deepgram
    try:
        from livekit.plugins import deepgram
        logger.info("Using Deepgram STT")
        return deepgram.STT()
    except ImportError:
        pass

    # Try custom Faster Whisper
    try:
        from livekit_integration.plugins.faster_whisper_stt import create_faster_whisper_stt
        logger.info("Using Faster Whisper STT (local)")
        return create_faster_whisper_stt()
    except ImportError:
        pass

    raise ImportError(
        "No STT plugin available. Install one of:\n"
        "  pip install livekit-plugins-openai\n"
        "  pip install livekit-plugins-deepgram"
    )


def _get_tts_plugin(llm_adapter=None):
    """Get best available TTS plugin"""
    # Try custom emotion TTS first
    try:
        from livekit_integration.plugins.emotion_tts import create_emotion_tts
        logger.info("Using Emotion TTS (with agent emotions)")
        return create_emotion_tts(llm_adapter=llm_adapter)
    except ImportError:
        pass

    # Try OpenAI TTS
    try:
        from livekit.plugins import openai
        logger.info("Using OpenAI TTS")
        return openai.TTS(voice="shimmer")
    except ImportError:
        pass

    # Try ElevenLabs
    try:
        from livekit.plugins import elevenlabs
        logger.info("Using ElevenLabs TTS")
        return elevenlabs.TTS()
    except ImportError:
        pass

    raise ImportError(
        "No TTS plugin available. Install one of:\n"
        "  pip install livekit-plugins-openai\n"
        "  pip install livekit-plugins-elevenlabs"
    )


def run_dev_mode():
    """Run in development mode with auto-reload"""
    try:
        from livekit.agents import cli
        cli.run_app(
            cli.WorkerOptions(entrypoint_fnc=entrypoint),
            dev_mode=True
        )
    except ImportError:
        print("livekit-agents not installed. Run: pip install livekit-agents")
        sys.exit(1)


def run_production_mode():
    """Run in production mode"""
    try:
        from livekit.agents import cli
        cli.run_app(cli.WorkerOptions(entrypoint_fnc=entrypoint))
    except ImportError:
        print("livekit-agents not installed. Run: pip install livekit-agents")
        sys.exit(1)


def run_standalone():
    """Run without LiveKit agents CLI (for testing)"""
    async def main():
        from livekit_integration.agent import LiveKitVoiceAgent
        from livekit_integration.config import get_livekit_config

        config = get_livekit_config()
        agent = LiveKitVoiceAgent(config)

        try:
            await agent.connect()
            await agent.start_voice_pipeline()
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            await agent.disconnect()

    asyncio.run(main())


def print_banner():
    """Print startup banner"""
    print("""
╔══════════════════════════════════════════════════════════════════╗
║          LANGGRAPH MULTI-AGENT VOICE SYSTEM (LiveKit)            ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                   ║
║  Production-ready WebRTC voice agent with intelligent routing     ║
║                                                                   ║
║  Agents:                                                          ║
║    📞 Receptionist - Greets and routes your request               ║
║    👔 HR Agent - Leave, policies, payroll                         ║
║    💻 IT Support - Tickets, VPN, technical issues                 ║
║    🤝 Customer Care - General inquiries, feedback                 ║
║                                                                   ║
║  Features:                                                        ║
║    ✓ WebRTC full-duplex communication                             ║
║    ✓ Interruption handling                                        ║
║    ✓ Multi-platform (web, mobile, phone)                          ║
║    ✓ Emotion-based voice differentiation                          ║
║    ✓ Conversation history preservation                            ║
║                                                                   ║
╚══════════════════════════════════════════════════════════════════╝
""")


def main():
    """Main entry point"""
    print_banner()

    # Parse command line arguments
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python voice_agent_livekit.py dev      # Development mode")
        print("  python voice_agent_livekit.py start    # Production mode")
        print("  python voice_agent_livekit.py test     # Test mode (no LiveKit)")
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
