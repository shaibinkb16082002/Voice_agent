"""STT Module - Direct function calls (no HTTP)
Exact copy from original voice_agent.py
"""
import os
from faster_whisper import WhisperModel
from dotenv import load_dotenv

load_dotenv()

# Global model
_whisper_model = None
MODEL_SIZE = os.getenv("WHISPER_MODEL", "base")


def load_model(model_size=None, device=None):
    """Load Whisper model - EXACT COPY from original"""
    global _whisper_model

    if model_size is None:
        model_size = MODEL_SIZE
    if device is None:
        device = os.getenv("WHISPER_DEVICE", "cpu")

    if WhisperModel is None:
        raise RuntimeError("faster-whisper is not installed")

    # Check if user specified a HuggingFace model
    hf_model = os.getenv("WHISPER_HF_MODEL")
    if hf_model:
        print(f"Loading HuggingFace model '{hf_model}' on {device}...")
        print("(This may take a while on first run as it downloads the model)")
        try:
            _whisper_model = WhisperModel(hf_model, device=device, download_root=None)
            print(f"✓ Loaded fine-tuned model: {hf_model}")
            return _whisper_model
        except Exception as e:
            print(f"Failed to load HuggingFace model '{hf_model}': {e}")
            print(f"Falling back to standard model: {model_size}")

    print(f"Loading faster-whisper model '{model_size}' on {device} (this may take a while)...")
    _whisper_model = WhisperModel(model_size, device=device)
    return _whisper_model


def transcribe_file(filename: str) -> dict:
    """Transcribe audio file - EXACT COPY from original voice_agent.py"""
    global _whisper_model

    # Load model if not loaded
    if _whisper_model is None:
        load_model()

    if _whisper_model is None:
        raise RuntimeError("Whisper model not loaded")

    print(f"Transcribing {filename} with faster-whisper...")

    # EXACT SAME SETTINGS AS ORIGINAL
    segments, info = _whisper_model.transcribe(
        filename,
        language="en",  # Force English for better Indian English accent recognition
        beam_size=5,    # Higher beam size for better accuracy
        vad_filter=True,  # Voice Activity Detection to filter silence
        vad_parameters=dict(
            threshold=0.5,
            min_speech_duration_ms=250,
            min_silence_duration_ms=2000,
            speech_pad_ms=400
        )
    )

    text = " ".join([s.text for s in segments])
    detected_lang = info.language if hasattr(info, 'language') else 'en'
    lang_prob = info.language_probability if hasattr(info, 'language_probability') else 1.0

    print(f"Transcription: {text}")
    print(f"Detected language: {detected_lang} (confidence: {lang_prob:.2f})")

    return {
        "text": text.strip(),
        "language": detected_lang,
        "confidence": lang_prob,
        "duration": getattr(info, 'duration', 0)
    }
