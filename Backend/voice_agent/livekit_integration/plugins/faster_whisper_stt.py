"""
Faster Whisper STT Plugin for LiveKit

Uses local Faster Whisper model for speech-to-text transcription.
Provides lower latency and no API costs compared to cloud STT.

Requirements:
    pip install faster-whisper
"""
import asyncio
import tempfile
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Check if LiveKit agents is available
try:
    from livekit.agents import stt
    LIVEKIT_AVAILABLE = True
except ImportError:
    LIVEKIT_AVAILABLE = False
    logger.warning("livekit-agents not installed. FasterWhisperSTT will be a stub.")


class FasterWhisperSTT:
    """Faster Whisper STT plugin for LiveKit

    Uses local Faster Whisper model for transcription.
    Compatible with LiveKit's STT interface.
    """

    def __init__(
        self,
        model_size: str = "base",
        device: str = "auto",
        compute_type: str = "auto",
        language: str = "en",
        beam_size: int = 5,
        vad_filter: bool = True
    ):
        """Initialize Faster Whisper STT

        Args:
            model_size: Model size (tiny, base, small, medium, large-v2, large-v3)
            device: Device to use (auto, cpu, cuda)
            compute_type: Compute type (auto, int8, float16, float32)
            language: Language code (en, es, fr, etc.)
            beam_size: Beam size for decoding
            vad_filter: Enable VAD filter
        """
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.language = language
        self.beam_size = beam_size
        self.vad_filter = vad_filter

        self._model = None
        self._initialized = False

    def _ensure_initialized(self):
        """Lazy initialization of the model"""
        if self._initialized:
            return

        try:
            from faster_whisper import WhisperModel

            # Determine device
            if self.device == "auto":
                import torch
                device = "cuda" if torch.cuda.is_available() else "cpu"
            else:
                device = self.device

            # Determine compute type
            if self.compute_type == "auto":
                compute_type = "float16" if device == "cuda" else "int8"
            else:
                compute_type = self.compute_type

            logger.info(f"Loading Faster Whisper model: {self.model_size}")
            logger.info(f"Device: {device}, Compute type: {compute_type}")

            self._model = WhisperModel(
                self.model_size,
                device=device,
                compute_type=compute_type
            )

            self._initialized = True
            logger.info("Faster Whisper model loaded successfully")

        except ImportError:
            raise ImportError(
                "faster-whisper not installed. "
                "Run: pip install faster-whisper"
            )
        except Exception as e:
            logger.error(f"Failed to load Faster Whisper: {e}")
            raise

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
            import numpy as np
            import soundfile as sf

            # Convert to numpy if needed
            if isinstance(audio_data, bytes):
                audio_array = np.frombuffer(audio_data, dtype=np.float32)
            else:
                audio_array = audio_data

            # Save to temp file (Faster Whisper requires file input)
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
            import os
            os.unlink(audio_file)

            return result

        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return ""

    def _transcribe_file(self, audio_file: str) -> str:
        """Synchronous transcription (called in executor)"""
        segments, info = self._model.transcribe(
            audio_file,
            language=self.language,
            beam_size=self.beam_size,
            vad_filter=self.vad_filter
        )

        # Combine segments
        text = " ".join([segment.text for segment in segments])
        return text.strip()


# LiveKit STT interface implementation (if available)
if LIVEKIT_AVAILABLE:
    class FasterWhisperSTTPlugin(stt.STT):
        """LiveKit-compatible Faster Whisper STT plugin"""

        def __init__(self, **kwargs):
            self._stt = FasterWhisperSTT(**kwargs)

        async def recognize(
            self,
            buffer: stt.SpeechData,
            *,
            language: Optional[str] = None
        ) -> stt.SpeechEvent:
            """Recognize speech from audio buffer

            Args:
                buffer: Audio data buffer
                language: Optional language override

            Returns:
                SpeechEvent with transcription
            """
            # Transcribe
            text = await self._stt.recognize(
                buffer.data,
                sample_rate=buffer.sample_rate
            )

            # Return event
            return stt.SpeechEvent(
                type=stt.SpeechEventType.FINAL_TRANSCRIPT,
                alternatives=[
                    stt.SpeechData(
                        text=text,
                        language=language or self._stt.language,
                        confidence=1.0
                    )
                ]
            )


# Convenience function
def create_faster_whisper_stt(**kwargs):
    """Create Faster Whisper STT instance

    Args:
        **kwargs: Arguments passed to FasterWhisperSTT

    Returns:
        FasterWhisperSTT or FasterWhisperSTTPlugin instance
    """
    if LIVEKIT_AVAILABLE:
        return FasterWhisperSTTPlugin(**kwargs)
    else:
        return FasterWhisperSTT(**kwargs)
