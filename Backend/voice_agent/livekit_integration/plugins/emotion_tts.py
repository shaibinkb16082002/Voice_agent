"""
Emotion-Aware TTS Plugin for LiveKit

Uses the ART TTS API (Chatterbox-based) with emotion support.
Wraps the existing TTS infrastructure for LiveKit compatibility.

Features:
- Emotion-based voice modulation
- Uses CUSTOM_TTS_API_URL from .env
- Fallback to local TTS options
"""
import asyncio
import tempfile
import logging
import os
import re
import io
from typing import Optional, AsyncIterator, Any

import numpy as np

logger = logging.getLogger(__name__)

# Check if LiveKit agents is available
try:
    from livekit.agents import tts
    from livekit.agents.tts import SynthesizedAudio, ChunkedStream
    LIVEKIT_AVAILABLE = True
except ImportError:
    LIVEKIT_AVAILABLE = False
    logger.warning("livekit-agents not installed. EmotionTTS will be a stub.")


class EmotionTTS:
    """Emotion-aware TTS using ART TTS API

    Uses the custom Chatterbox-based TTS API configured in .env.
    Supports emotion tags from LangGraph agents:
    - [HAPPY], [FRIENDLY], [EXCITED]
    - [PROFESSIONAL], [CALM], [NEUTRAL]
    """

    def __init__(
        self,
        llm_adapter=None,
        api_url: Optional[str] = None,
        default_emotion: str = "friendly"
    ):
        """Initialize Emotion TTS

        Args:
            llm_adapter: LangGraphLLM to get emotion from
            api_url: TTS API URL (uses CUSTOM_TTS_API_URL env var if None)
            default_emotion: Default emotion if none specified
        """
        from dotenv import load_dotenv
        load_dotenv()

        self.llm_adapter = llm_adapter
        self.default_emotion = default_emotion

        # Use ART TTS API from .env
        self.api_url = api_url or os.getenv(
            "CUSTOM_TTS_API_URL",
            "https://ai.arttechgroup.com:7777/tts/"
        )

        # Remove trailing slash if present for consistency
        self.api_url = self.api_url.rstrip('/')

        logger.info(f"EmotionTTS initialized with API: {self.api_url}")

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
            if self.llm_adapter and hasattr(self.llm_adapter, 'get_last_emotion'):
                emotion = self.llm_adapter.get_last_emotion()
            else:
                emotion = self.default_emotion

        # Clean text (remove emotion tags)
        clean_text = self._remove_emotion_tags(text)

        if not clean_text:
            return b""

        logger.info(f"TTS: emotion={emotion}, text={clean_text[:50]}...")

        # Try ART TTS API first
        try:
            audio = await self._synthesize_art_api(clean_text, emotion)
            if audio:
                return audio
        except Exception as e:
            logger.warning(f"ART TTS API failed: {e}")

        # Fall back to local TTS
        try:
            audio = await self._synthesize_local(clean_text, emotion)
            return audio
        except Exception as e:
            logger.error(f"Local TTS failed: {e}")
            return b""

    async def _synthesize_art_api(self, text: str, emotion: str) -> Optional[bytes]:
        """Synthesize using ART TTS API (Chatterbox-based)"""
        import aiohttp
        import ssl

        # Create SSL context that doesn't verify (for self-signed certs)
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE

        # Use synthesize-emotion endpoint
        url = f"{self.api_url}/synthesize-emotion"

        # Form data (not JSON for this endpoint)
        form_data = aiohttp.FormData()
        form_data.add_field('text', text)
        form_data.add_field('emotion', emotion.lower())

        try:
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.post(url, data=form_data, timeout=aiohttp.ClientTimeout(total=30)) as response:
                    if response.status == 200:
                        audio_data = await response.read()
                        logger.info(f"TTS API returned {len(audio_data)} bytes")
                        return audio_data
                    else:
                        error_text = await response.text()
                        logger.warning(f"TTS API returned {response.status}: {error_text}")
                        return None
        except asyncio.TimeoutError:
            logger.warning("TTS API timeout")
            return None
        except Exception as e:
            logger.warning(f"TTS API connection error: {e}")
            return None

    async def _synthesize_local(self, text: str, emotion: str) -> bytes:
        """Synthesize using local TTS (pyttsx3)"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self._synthesize_local_sync,
            text,
            emotion
        )

    def _synthesize_local_sync(self, text: str, emotion: str) -> bytes:
        """Synchronous local TTS"""
        try:
            import pyttsx3
            import soundfile as sf

            engine = pyttsx3.init()

            # Try to use female voice
            voices = engine.getProperty('voices')
            for voice in voices:
                if 'female' in voice.name.lower() or 'zira' in voice.name.lower():
                    engine.setProperty('voice', voice.id)
                    break

            # Set rate based on emotion
            base_rate = 180
            if emotion in ('excited', 'happy'):
                engine.setProperty('rate', int(base_rate * 1.1))
            elif emotion in ('calm', 'professional'):
                engine.setProperty('rate', int(base_rate * 0.9))
            else:
                engine.setProperty('rate', base_rate)

            # Save to temp file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                engine.save_to_file(text, tmp.name)
                engine.runAndWait()

                # Read audio data
                with open(tmp.name, 'rb') as f:
                    audio_data = f.read()

                # Clean up
                try:
                    os.unlink(tmp.name)
                except:
                    pass

                return audio_data

        except Exception as e:
            logger.error(f"pyttsx3 TTS failed: {e}")
            # Return empty WAV as fallback
            return self._create_empty_wav()

    def _create_empty_wav(self) -> bytes:
        """Create an empty WAV file"""
        import struct

        # WAV header for empty audio (44 bytes header + 0 data)
        sample_rate = 16000
        channels = 1
        bits_per_sample = 16

        header = struct.pack(
            '<4sI4s4sIHHIIHH4sI',
            b'RIFF', 36, b'WAVE', b'fmt ', 16,
            1,  # PCM format
            channels,
            sample_rate,
            sample_rate * channels * bits_per_sample // 8,
            channels * bits_per_sample // 8,
            bits_per_sample,
            b'data', 0
        )
        return header

    def _remove_emotion_tags(self, text: str) -> str:
        """Remove emotion tags from text"""
        pattern = r'^\[?(EXCITED|HAPPY|SAD|ANGRY|CALM|FRIENDLY|NEUTRAL|PROFESSIONAL)\]?\s*'
        clean = re.sub(pattern, '', text, flags=re.IGNORECASE).strip()
        return clean


# LiveKit TTS interface implementation
if LIVEKIT_AVAILABLE:
    class EmotionTTSChunkedStream(ChunkedStream):
        """Chunked stream for emotion TTS"""

        def __init__(self, tts_instance: 'EmotionTTSPlugin', text: str, conn_options: Any = None):
            super().__init__(tts=tts_instance, input_text=text, conn_options=conn_options)
            self._tts = tts_instance
            self._text = text

        async def _run(self, output_emitter):
            """Generate audio and push to output emitter

            Args:
                output_emitter: AudioEmitter from LiveKit framework

            This method generates audio and pushes it using the AudioEmitter API.
            Following the same pattern as OpenAI TTS plugin.
            """
            import soundfile as sf

            # Get audio from TTS
            audio_data = await self._tts._tts.synthesize(self._text)

            if not audio_data or len(audio_data) <= 44:
                logger.warning("No audio data generated by TTS")
                return

            try:
                # Parse WAV audio (keep in original int16 format for better quality)
                audio_array, sample_rate = sf.read(io.BytesIO(audio_data), dtype='int16')

                # Ensure mono
                if audio_array.ndim > 1:
                    audio_array = audio_array.mean(axis=1).astype(np.int16)

                # Initialize the emitter with proper parameters
                import uuid
                output_emitter.initialize(
                    request_id=str(uuid.uuid4()),
                    sample_rate=sample_rate,
                    num_channels=1,
                    mime_type="audio/pcm"
                )

                # Push audio bytes to emitter (as int16 PCM)
                audio_bytes = audio_array.tobytes()
                output_emitter.push(audio_bytes)

                # Flush to signal all data has been pushed (critical!)
                output_emitter.flush()

                logger.info(f"TTS audio complete: {len(audio_array)} samples @ {sample_rate}Hz (int16 PCM)")

            except Exception as e:
                logger.error(f"Error processing audio: {e}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")


    class EmotionTTSPlugin(tts.TTS):
        """LiveKit-compatible Emotion TTS plugin"""

        def __init__(self, **kwargs):
            super().__init__(
                capabilities=tts.TTSCapabilities(
                    streaming=False
                ),
                sample_rate=24000,  # Standard TTS sample rate
                num_channels=1      # Mono audio
            )
            self._tts = EmotionTTS(**kwargs)
            logger.info("EmotionTTSPlugin initialized")

        def synthesize(self, text: str, *, conn_options: Any = None) -> ChunkedStream:
            """Synthesize text to speech

            Args:
                text: Text to synthesize
                conn_options: Connection options (for LiveKit 1.3.x compatibility)

            Returns:
                ChunkedStream with audio data
            """
            return EmotionTTSChunkedStream(self, text, conn_options)


def create_emotion_tts(**kwargs) -> 'EmotionTTSPlugin':
    """Create Emotion TTS instance

    Args:
        **kwargs: Arguments passed to EmotionTTS

    Returns:
        EmotionTTSPlugin instance
    """
    if not LIVEKIT_AVAILABLE:
        raise ImportError("livekit-agents not installed")
    return EmotionTTSPlugin(**kwargs)
