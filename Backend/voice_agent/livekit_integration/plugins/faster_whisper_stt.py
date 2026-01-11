"""
Faster Whisper STT Plugin for LiveKit

Uses local Faster Whisper model for speech-to-text transcription.
Wraps the existing services/stt.py for LiveKit compatibility.

Requirements:
    pip install faster-whisper livekit-agents
"""
import asyncio
import tempfile
import logging
import os
from typing import Optional, Any

import soundfile as sf
import numpy as np

logger = logging.getLogger(__name__)

# Check if LiveKit agents is available
try:
    from livekit.agents import stt
    LIVEKIT_AVAILABLE = True
except ImportError:
    LIVEKIT_AVAILABLE = False
    logger.warning("livekit-agents not installed. FasterWhisperSTT will be a stub.")


class FasterWhisperSTT:
    """Faster Whisper STT for LiveKit

    Uses the existing services/stt.py which is already configured and working.
    """

    def __init__(
        self,
        model_size: str = None,
        device: str = None,
        language: str = "en"
    ):
        """Initialize Faster Whisper STT

        Args:
            model_size: Model size (uses WHISPER_MODEL env var if None)
            device: Device to use (uses WHISPER_DEVICE env var if None)
            language: Language code
        """
        from dotenv import load_dotenv
        load_dotenv()

        self.model_size = model_size or os.getenv("WHISPER_MODEL", "base")
        self.device = device or os.getenv("WHISPER_DEVICE", "cpu")
        self.language = language
        self._initialized = False

    def _ensure_initialized(self):
        """Lazy initialization of the model"""
        if self._initialized:
            return

        # Use existing stt service
        from services import stt as stt_service
        stt_service.load_model(self.model_size, self.device)
        self._initialized = True
        logger.info(f"Faster Whisper STT initialized: model={self.model_size}, device={self.device}")

    async def recognize(self, audio_data, sample_rate: int = 16000) -> str:
        """Transcribe audio data

        Args:
            audio_data: Audio samples (numpy array or bytes)
            sample_rate: Audio sample rate

        Returns:
            Transcribed text
        """
        self._ensure_initialized()

        try:
            # Convert to numpy if needed
            if isinstance(audio_data, bytes):
                audio_array = np.frombuffer(audio_data, dtype=np.float32)
            else:
                audio_array = np.array(audio_data, dtype=np.float32)

            # Ensure audio is 1D
            if audio_array.ndim > 1:
                audio_array = audio_array.flatten()

            # Save to temp file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                sf.write(tmp.name, audio_array, sample_rate)
                audio_file = tmp.name

            # Transcribe in executor to not block
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                self._transcribe_file,
                audio_file
            )

            # Clean up temp file
            try:
                os.unlink(audio_file)
            except:
                pass

            return result

        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return ""

    def _transcribe_file(self, audio_file: str) -> str:
        """Synchronous transcription using services/stt.py"""
        from services import stt as stt_service
        result = stt_service.transcribe_file(audio_file)
        return result.get("text", "").strip()


# LiveKit STT interface implementation - simplified version
if LIVEKIT_AVAILABLE:
    class FasterWhisperSTTPlugin(stt.STT):
        """LiveKit-compatible Faster Whisper STT plugin

        Simplified implementation that works with LiveKit agents 1.3.x
        """

        def __init__(self, **kwargs):
            super().__init__(
                capabilities=stt.STTCapabilities(
                    streaming=False,
                    interim_results=False
                )
            )
            self._stt = FasterWhisperSTT(**kwargs)
            logger.info("FasterWhisperSTTPlugin initialized")

        async def _recognize_impl(
            self,
            buffer: Any,  # Use Any to avoid AudioBuffer import issues
            *,
            language: Optional[str] = None,
            conn_options: Any = None  # LiveKit 1.3.x passes this, ignore it
        ) -> stt.SpeechEvent:
            """Recognize speech from audio buffer"""
            try:
                # Extract audio data from buffer
                if hasattr(buffer, 'data'):
                    audio_data = buffer.data
                elif hasattr(buffer, 'frame'):
                    audio_data = buffer.frame.data if hasattr(buffer.frame, 'data') else buffer.frame
                else:
                    audio_data = buffer

                # Get sample rate
                if hasattr(buffer, 'sample_rate'):
                    sample_rate = buffer.sample_rate
                elif hasattr(buffer, 'frame') and hasattr(buffer.frame, 'sample_rate'):
                    sample_rate = buffer.frame.sample_rate
                else:
                    sample_rate = 16000

                # Transcribe
                text = await self._stt.recognize(audio_data, sample_rate)
                logger.info(f"Transcribed: {text}")

                # Return event
                return stt.SpeechEvent(
                    type=stt.SpeechEventType.FINAL_TRANSCRIPT,
                    alternatives=[
                        stt.SpeechData(
                            text=text,
                            language=language or self._stt.language
                        )
                    ]
                )
            except Exception as e:
                logger.error(f"STT recognition error: {e}")
                # Return empty transcription on error
                return stt.SpeechEvent(
                    type=stt.SpeechEventType.FINAL_TRANSCRIPT,
                    alternatives=[
                        stt.SpeechData(
                            text="",
                            language=language or "en"
                        )
                    ]
                )


def create_faster_whisper_stt(**kwargs) -> 'FasterWhisperSTTPlugin':
    """Create Faster Whisper STT instance

    Args:
        **kwargs: Arguments passed to FasterWhisperSTT

    Returns:
        FasterWhisperSTTPlugin instance
    """
    if not LIVEKIT_AVAILABLE:
        raise ImportError("livekit-agents not installed")
    return FasterWhisperSTTPlugin(**kwargs)
