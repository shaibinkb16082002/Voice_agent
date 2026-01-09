"""
Emotion-Aware TTS Plugin for LiveKit

Uses Chatterbox API or fallback TTS with emotion support.
Integrates with LangGraph to get emotion from agent responses.

Features:
- Emotion-based voice modulation
- Agent-specific voice characteristics
- Fallback chain (Chatterbox -> pyttsx3 -> espeak)
"""
import asyncio
import tempfile
import logging
import re
from typing import Optional, AsyncIterator

logger = logging.getLogger(__name__)

# Check if LiveKit agents is available
try:
    from livekit.agents import tts
    LIVEKIT_AVAILABLE = True
except ImportError:
    LIVEKIT_AVAILABLE = False
    logger.warning("livekit-agents not installed. EmotionTTS will be a stub.")


class EmotionTTS:
    """Emotion-aware TTS for multi-agent voice system

    Supports emotion tags from LangGraph agents:
    - [HAPPY], [FRIENDLY], [EXCITED]
    - [PROFESSIONAL], [CALM], [NEUTRAL]
    - [SAD], [ANGRY]
    """

    # Emotion to voice parameters mapping
    EMOTION_PARAMS = {
        "happy": {"rate": 1.1, "pitch": 1.1, "volume": 1.0},
        "friendly": {"rate": 1.0, "pitch": 1.05, "volume": 1.0},
        "excited": {"rate": 1.15, "pitch": 1.15, "volume": 1.1},
        "professional": {"rate": 0.95, "pitch": 1.0, "volume": 1.0},
        "calm": {"rate": 0.9, "pitch": 0.95, "volume": 0.9},
        "neutral": {"rate": 1.0, "pitch": 1.0, "volume": 1.0},
        "sad": {"rate": 0.85, "pitch": 0.9, "volume": 0.8},
        "angry": {"rate": 1.1, "pitch": 1.1, "volume": 1.2},
    }

    def __init__(
        self,
        llm_adapter=None,
        chatterbox_url: Optional[str] = None,
        default_emotion: str = "friendly"
    ):
        """Initialize Emotion TTS

        Args:
            llm_adapter: LangGraphLLMAdapter to get emotion from
            chatterbox_url: Chatterbox API URL (uses env var if None)
            default_emotion: Default emotion if none specified
        """
        self.llm_adapter = llm_adapter
        self.default_emotion = default_emotion

        import os
        self.chatterbox_url = chatterbox_url or os.getenv(
            "CHATTERBOX_API_URL",
            "http://localhost:8003"
        )

        self._chatterbox_available = None

    async def synthesize(self, text: str, emotion: Optional[str] = None) -> bytes:
        """Synthesize speech from text

        Args:
            text: Text to synthesize
            emotion: Emotion override (uses adapter emotion if None)

        Returns:
            Audio data as bytes (WAV format)
        """
        # Get emotion from adapter if not specified
        if emotion is None:
            if self.llm_adapter:
                emotion = self.llm_adapter.get_last_emotion()
            else:
                emotion = self.default_emotion

        # Clean text (remove emotion tags)
        clean_text = self._remove_emotion_tags(text)

        if not clean_text:
            return b""

        logger.info(f"TTS: emotion={emotion}, text={clean_text[:50]}...")

        # Try Chatterbox first
        try:
            audio = await self._synthesize_chatterbox(clean_text, emotion)
            if audio:
                return audio
        except Exception as e:
            logger.warning(f"Chatterbox TTS failed: {e}")

        # Fall back to local TTS
        try:
            audio = await self._synthesize_local(clean_text, emotion)
            return audio
        except Exception as e:
            logger.error(f"Local TTS failed: {e}")
            return b""

    async def _synthesize_chatterbox(self, text: str, emotion: str) -> Optional[bytes]:
        """Synthesize using Chatterbox API"""
        import aiohttp

        url = f"{self.chatterbox_url}/tts"
        payload = {
            "text": text,
            "emotion": emotion
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, timeout=30) as response:
                    if response.status == 200:
                        return await response.read()
                    else:
                        logger.warning(f"Chatterbox returned {response.status}")
                        return None
        except Exception as e:
            logger.warning(f"Chatterbox connection error: {e}")
            return None

    async def _synthesize_local(self, text: str, emotion: str) -> bytes:
        """Synthesize using local TTS (pyttsx3 or espeak)"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self._synthesize_local_sync,
            text,
            emotion
        )

    def _synthesize_local_sync(self, text: str, emotion: str) -> bytes:
        """Synchronous local TTS"""
        params = self.EMOTION_PARAMS.get(emotion, self.EMOTION_PARAMS["neutral"])

        try:
            # Try pyttsx3
            import pyttsx3
            import soundfile as sf
            import numpy as np

            engine = pyttsx3.init()

            # Apply emotion parameters
            rate = engine.getProperty('rate')
            engine.setProperty('rate', int(rate * params["rate"]))

            volume = engine.getProperty('volume')
            engine.setProperty('volume', volume * params["volume"])

            # Save to temp file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                engine.save_to_file(text, tmp.name)
                engine.runAndWait()

                # Read audio data
                with open(tmp.name, 'rb') as f:
                    audio_data = f.read()

                # Clean up
                import os
                os.unlink(tmp.name)

                return audio_data

        except ImportError:
            logger.warning("pyttsx3 not available, trying espeak")

        try:
            # Fall back to espeak
            import subprocess

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                # Build espeak command with emotion parameters
                speed = int(175 * params["rate"])
                pitch = int(50 * params["pitch"])

                subprocess.run([
                    "espeak",
                    "-w", tmp.name,
                    "-s", str(speed),
                    "-p", str(pitch),
                    text
                ], check=True, capture_output=True)

                # Read audio data
                with open(tmp.name, 'rb') as f:
                    audio_data = f.read()

                import os
                os.unlink(tmp.name)

                return audio_data

        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.error("No local TTS available (pyttsx3 or espeak)")
            raise RuntimeError("No TTS backend available")

    def _remove_emotion_tags(self, text: str) -> str:
        """Remove emotion tags from text"""
        pattern = r'^\[?(EXCITED|HAPPY|SAD|ANGRY|CALM|FRIENDLY|NEUTRAL|PROFESSIONAL)\]?\s*'
        clean = re.sub(pattern, '', text, flags=re.IGNORECASE).strip()
        return clean


# LiveKit TTS interface implementation (if available)
if LIVEKIT_AVAILABLE:
    class EmotionTTSPlugin(tts.TTS):
        """LiveKit-compatible Emotion TTS plugin"""

        def __init__(self, **kwargs):
            self._tts = EmotionTTS(**kwargs)

        async def synthesize(self, text: str) -> tts.ChunkedStream:
            """Synthesize text to speech

            Args:
                text: Text to synthesize

            Yields:
                SynthesizedAudio chunks
            """
            # Get audio
            audio_data = await self._tts.synthesize(text)

            if audio_data:
                # Parse WAV and yield audio
                import soundfile as sf
                import io

                try:
                    data, sample_rate = sf.read(io.BytesIO(audio_data))
                    yield tts.SynthesizedAudio(
                        data=data,
                        sample_rate=sample_rate
                    )
                except Exception as e:
                    logger.error(f"Error parsing audio: {e}")


# Convenience function
def create_emotion_tts(**kwargs):
    """Create Emotion TTS instance

    Args:
        **kwargs: Arguments passed to EmotionTTS

    Returns:
        EmotionTTS or EmotionTTSPlugin instance
    """
    if LIVEKIT_AVAILABLE:
        return EmotionTTSPlugin(**kwargs)
    else:
        return EmotionTTS(**kwargs)
