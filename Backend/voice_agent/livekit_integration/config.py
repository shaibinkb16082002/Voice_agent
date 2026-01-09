"""
LiveKit Configuration

Manages LiveKit server connection settings and credentials.
Supports both LiveKit Cloud and self-hosted deployments.
"""
import os
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


@dataclass
class LiveKitConfig:
    """LiveKit connection configuration"""

    # Server URL (WebSocket)
    url: str = ""

    # API credentials
    api_key: str = ""
    api_secret: str = ""

    # Room settings
    room_name: str = "voice-agent-room"

    # Agent settings
    agent_name: str = "multi-agent-voice-assistant"

    # Audio settings
    sample_rate: int = 16000
    channels: int = 1

    # VAD settings
    vad_threshold: float = 0.5
    min_silence_duration_ms: int = 500
    speech_pad_ms: int = 300

    # TTS settings
    default_emotion: str = "friendly"

    # Session settings
    max_session_duration_minutes: int = 30
    idle_timeout_seconds: int = 300

    @classmethod
    def from_env(cls) -> "LiveKitConfig":
        """Load configuration from environment variables

        Environment variables:
            LIVEKIT_URL: LiveKit server WebSocket URL
            LIVEKIT_API_KEY: API key for authentication
            LIVEKIT_API_SECRET: API secret for authentication
            LIVEKIT_ROOM_NAME: Default room name (optional)

        Returns:
            LiveKitConfig instance
        """
        return cls(
            url=os.getenv("LIVEKIT_URL", "ws://localhost:7880"),
            api_key=os.getenv("LIVEKIT_API_KEY", ""),
            api_secret=os.getenv("LIVEKIT_API_SECRET", ""),
            room_name=os.getenv("LIVEKIT_ROOM_NAME", "voice-agent-room"),
            agent_name=os.getenv("LIVEKIT_AGENT_NAME", "multi-agent-voice-assistant"),
            sample_rate=int(os.getenv("LIVEKIT_SAMPLE_RATE", "16000")),
            vad_threshold=float(os.getenv("LIVEKIT_VAD_THRESHOLD", "0.5")),
            min_silence_duration_ms=int(os.getenv("LIVEKIT_SILENCE_MS", "500")),
        )

    def validate(self) -> bool:
        """Validate configuration

        Returns:
            True if configuration is valid
        """
        if not self.url:
            print("Error: LIVEKIT_URL not set")
            return False

        if not self.api_key or not self.api_secret:
            print("Warning: LIVEKIT_API_KEY or LIVEKIT_API_SECRET not set")
            print("Anonymous connections may not work with all LiveKit servers")

        return True

    def get_connection_info(self) -> dict:
        """Get connection info for debugging

        Returns:
            Dict with connection parameters (secrets masked)
        """
        return {
            "url": self.url,
            "api_key": self.api_key[:4] + "..." if self.api_key else "NOT SET",
            "api_secret": "***" if self.api_secret else "NOT SET",
            "room_name": self.room_name,
            "agent_name": self.agent_name,
            "sample_rate": self.sample_rate,
            "vad_threshold": self.vad_threshold
        }


def get_livekit_config() -> LiveKitConfig:
    """Get LiveKit configuration from environment

    Returns:
        Configured LiveKitConfig instance
    """
    config = LiveKitConfig.from_env()
    return config


# Default configuration for quick testing
DEFAULT_CONFIG = LiveKitConfig(
    url="ws://localhost:7880",
    api_key="devkey",
    api_secret="secret",
    room_name="test-room"
)


# LiveKit Cloud configuration template
CLOUD_CONFIG_TEMPLATE = """
# LiveKit Cloud Configuration
# Add these to your .env file:

LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_api_key
LIVEKIT_API_SECRET=your_api_secret
LIVEKIT_ROOM_NAME=voice-agent-room
"""


def print_setup_instructions():
    """Print LiveKit setup instructions"""
    print("""
╔══════════════════════════════════════════════════════════════════╗
║                    LiveKit Setup Instructions                      ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                    ║
║  Option 1: LiveKit Cloud (Recommended for production)              ║
║  ─────────────────────────────────────────────────────             ║
║  1. Sign up at https://livekit.io                                  ║
║  2. Create a new project                                           ║
║  3. Get your API credentials                                       ║
║  4. Add to .env:                                                   ║
║     LIVEKIT_URL=wss://your-project.livekit.cloud                   ║
║     LIVEKIT_API_KEY=your_key                                       ║
║     LIVEKIT_API_SECRET=your_secret                                 ║
║                                                                    ║
║  Option 2: Self-Hosted (Development/Testing)                       ║
║  ───────────────────────────────────────────                       ║
║  1. Install Docker                                                 ║
║  2. Run LiveKit server:                                            ║
║     docker run -d -p 7880:7880 -p 7881:7881/udp \\                  ║
║       livekit/livekit-server --dev                                 ║
║  3. Add to .env:                                                   ║
║     LIVEKIT_URL=ws://localhost:7880                                ║
║     LIVEKIT_API_KEY=devkey                                         ║
║     LIVEKIT_API_SECRET=secret                                      ║
║                                                                    ║
╚══════════════════════════════════════════════════════════════════╝
""")


if __name__ == "__main__":
    print_setup_instructions()
    config = get_livekit_config()
    print("\nCurrent Configuration:")
    for key, value in config.get_connection_info().items():
        print(f"  {key}: {value}")
