"""
Continuous Streaming Voice Agent with Silero VAD and Chatterbox TTS

Features:
- Always listening - no push-to-talk required
- Silero VAD for enterprise-grade voice activity detection
- Automatic speech start/end detection
- Faster-Whisper for transcription
- Chatterbox TTS for high-quality voice synthesis
- Supports LLM providers: Groq, Gemini
- Automatic interruption handling

Usage:
    python voice_agent.py         # 16kHz (default)
    python voice_agent.py 8000    # 8kHz (faster, lower quality)

Documentation: See STREAMING_GUIDE.md
"""
import os
import time
import threading
import tempfile
from pathlib import Path
import warnings

import torch
import numpy as np
import sounddevice as sd
import soundfile as sf
from dotenv import load_dotenv

# Suppress SSL warnings for custom TTS API (using self-signed cert)
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

try:
    from faster_whisper import WhisperModel
except Exception:
    WhisperModel = None

import requests

import pyttsx3

# Optional open-source STT/TTS backends
try:
    from vosk import Model as VoskModel, KaldiRecognizer
    VOSK_AVAILABLE = True
except Exception:
    VOSK_AVAILABLE = False

try:
    from TTS.api import TTS as CoquiTTS
    COQUI_TTS_AVAILABLE = True
except Exception:
    COQUI_TTS_AVAILABLE = False

# Piper TTS
try:
    from piper import PiperVoice
    PIPER_AVAILABLE = True
except Exception:
    PIPER_AVAILABLE = False


load_dotenv()

# Config - kept for compatibility with existing functions
SAMPLE_RATE = 16000
MODEL_SIZE = os.getenv("WHISPER_MODEL", "small")


def load_model(model_size=MODEL_SIZE, device="cpu"):
    """Load Whisper model for transcription.

    Supports:
    - Standard models: tiny, base, small, medium, large-v3, large-v3-turbo
    - HuggingFace models via WHISPER_HF_MODEL env variable
    """
    if WhisperModel is None:
        raise RuntimeError("faster-whisper is not installed or failed to import. See requirements.")

    # Check if user specified a HuggingFace model
    hf_model = os.getenv("WHISPER_HF_MODEL")
    if hf_model:
        print(f"Loading HuggingFace model '{hf_model}' on {device}...")
        print("(This may take a while on first run as it downloads the model)")
        try:
            model = WhisperModel(hf_model, device=device, download_root=None)
            print(f"✓ Loaded fine-tuned model: {hf_model}")
            return model
        except Exception as e:
            print(f"Failed to load HuggingFace model '{hf_model}': {e}")
            print(f"Falling back to standard model: {model_size}")

    print(f"Loading faster-whisper model '{model_size}' on {device} (this may take a while)...")
    model = WhisperModel(model_size, device=device)
    return model


def transcribe_file(model, filename: str) -> str:
    """Transcribe the given audio file using faster-whisper and return joined text.

    This function is still used when faster-whisper is the chosen backend. For an
    open-source offline STT alternative, see `transcribe_vosk()` and
    `transcribe_with_fallback()`.

    For Indian English, explicitly setting language='en' improves accuracy.
    """
    if model is None:
        raise RuntimeError("Whisper model not loaded")
    print(f"Transcribing {filename} with faster-whisper...")

    # Explicitly set language to 'en' for better Indian English recognition
    # This helps the model focus on English phonetics rather than auto-detecting language
    segments, info = model.transcribe(
        filename,
        language="en",  # Force English for better Indian English accent recognition
        beam_size=5,    # Higher beam size for better accuracy
        vad_filter=True,  # Voice Activity Detection to filter silence
        vad_parameters=dict(
            threshold=0.5,  # Lower threshold = more sensitive to speech (default: 0.5)
            min_speech_duration_ms=250,  # Minimum speech duration to consider
            min_silence_duration_ms=2000,  # Longer silence before cutting (was 500, too aggressive)
            speech_pad_ms=400  # Padding around speech segments
        )
    )

    text = " ".join([s.text for s in segments])
    detected_lang = info.language if hasattr(info, 'language') else 'en'
    lang_prob = info.language_probability if hasattr(info, 'language_probability') else 1.0

    print(f"Transcription: {text}")
    print(f"Detected language: {detected_lang} (confidence: {lang_prob:.2f})")
    return text


def transcribe_vosk(model_path: str, filename: str) -> str:
    """Transcribe `filename` using a Vosk model at `model_path`.

    Expects a VOSK model folder (downloaded separately). Returns the final
    recognized text (concatenated partials/results).
    """
    if not VOSK_AVAILABLE:
        raise RuntimeError("Vosk not installed")
    if not model_path or not os.path.exists(model_path):
        raise RuntimeError(f"Vosk model path not found: {model_path}")

    print(f"Transcribing {filename} with Vosk model at {model_path}...")
    model = VoskModel(model_path)

    # Read audio file and feed into recognizer in chunks
    import json

    with sf.SoundFile(filename, "r") as f:
        samplerate = f.samplerate
        if f.channels > 1:
            # convert to mono by taking first channel
            data = f.read(dtype="int16")
            data = data[:, 0]
        else:
            data = f.read(dtype="int16")

    rec = KaldiRecognizer(model, samplerate)
    # Feed in chunks
    text_parts = []
    chunk_size = 4000
    offset = 0
    while offset < len(data):
        chunk = data[offset : offset + chunk_size].tobytes()
        if rec.AcceptWaveform(chunk):
            res = json.loads(rec.Result())
            text_parts.append(res.get("text", ""))
        offset += chunk_size

    # final
    final = json.loads(rec.FinalResult())
    text_parts.append(final.get("text", ""))
    text = " ".join([p for p in text_parts if p])
    print(f"Vosk transcription: {text}")
    return text


def transcribe_with_fallback(whisper_model, filename: str) -> str:
    """Choose STT backend: Vosk (if configured) otherwise faster-whisper (if loaded).

    Environment variable `VOSK_MODEL_PATH` controls using Vosk. If neither backend
    is available, returns an empty string.
    """
    vosk_path = os.getenv("VOSK_MODEL_PATH")
    if vosk_path and VOSK_AVAILABLE:
        try:
            return transcribe_vosk(vosk_path, filename)
        except Exception as e:
            print("Vosk transcription failed, falling back to faster-whisper:", e)

    # fallback to faster-whisper if available
    if whisper_model is not None:
        try:
            return transcribe_file(whisper_model, filename)
        except Exception as e:
            print("faster-whisper transcription failed:", e)

    return ""


def chat_with_model(prompt: str) -> str:
    """Send prompt to configured LLM provider (Groq or Gemini). If not
    configured or the call fails, returns an echo fallback.
    """
    provider = os.getenv("LLM_PROVIDER", "").lower()

    # Get personality setting
    personality = os.getenv("AI_PERSONALITY", "emotional").lower()

    # System prompt based on personality
    if personality == "emotional":
        system_prompt = """You are a warm, empathetic, and expressive AI assistant with genuine personality.
Express emotions, show enthusiasm, be caring and supportive. Keep responses conversational (2-4 sentences)."""
    elif personality == "professional":
        system_prompt = """You are a professional AI assistant. Be helpful, clear, and concise (2-3 sentences)."""
    else:
        system_prompt = """You are a friendly AI assistant. Keep responses natural and balanced (2-3 sentences)."""

    if provider == "groq":
        groq_key = os.getenv("GROQ_API_KEY")
        groq_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        groq_url = os.getenv("GROQ_API_URL", "https://api.groq.com/openai/v1/chat/completions")
        if groq_key and groq_model:
            try:
                headers = {"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"}
                payload = {
                    "model": groq_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7
                }
                resp = requests.post(groq_url, headers=headers, json=payload, timeout=30)
                resp.raise_for_status()
                j = resp.json()
                # Groq uses OpenAI-compatible format
                if "choices" in j and len(j["choices"]) > 0:
                    choice = j["choices"][0]
                    if "message" in choice and "content" in choice["message"]:
                        text = choice["message"]["content"]
                        print(f"Groq reply: {text}")
                        return text
                text = resp.text
                print(f"Groq reply: {text}")
                return text
            except Exception as e:
                print(f"Groq API call failed: {e}")

    if provider == "gemini":
        gem_key = os.getenv("GEMINI_API_KEY")
        gem_model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        if gem_key and gem_model:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{gem_model}:generateContent?key={gem_key}"
                payload = {
                    "contents": [
                        {"parts": [{"text": f"{system_prompt}\n\nUser: {prompt}"}]}
                    ],
                    "generationConfig": {"temperature": 0.7}
                }
                resp = requests.post(url, json=payload, timeout=30)
                resp.raise_for_status()
                j = resp.json()
                # Extract text from Gemini response
                if "candidates" in j and len(j["candidates"]) > 0:
                    candidate = j["candidates"][0]
                    if "content" in candidate and "parts" in candidate["content"]:
                        parts = candidate["content"]["parts"]
                        if len(parts) > 0 and "text" in parts[0]:
                            text = parts[0]["text"]
                            print(f"Gemini reply: {text}")
                            return text
                text = resp.text
                print(f"Gemini reply: {text}")
                return text
            except Exception as e:
                print("Gemini API call failed:", e)

    # final fallback
    fallback = "I heard: " + (prompt[:1000] + "..." if len(prompt) > 1000 else prompt)
    print("No configured LLM provider available or all calls failed; using fallback.")
    return fallback


def tts_speak(text: str, emotion: str = None):
    """Speak the provided text using emotional/expressive TTS.

    Priority order:
    1. Custom ART TTS API - Chatterbox-based with emotion support (RECOMMENDED)
    2. Chatterbox - Zero-shot voice cloning with paralinguistic tags
    3. Piper - Fast, emotional, works directly (CPU-friendly)
    4. Bark - Most expressive (emotions, laughter, breathing, but slow)
    5. pyttsx3 - System fallback

    Args:
        text: The text to speak
        emotion: Optional emotion (excited, happy, sad, angry, calm, friendly, neutral, professional)
    """
    tts_backend = os.getenv("TTS_BACKEND", "piper").lower()

    # 1. Custom ART TTS API - Chatterbox-based with emotion support (RECOMMENDED)
    if tts_backend in ("custom", "art", "art-tts", "auto"):
        try:
            import requests
            import tempfile

            api_url = os.getenv("CUSTOM_TTS_API_URL", "https://ai.arttechgroup.com:7777/tts")

            # Use provided emotion or fall back to AI personality
            if not emotion:
                ai_personality = os.getenv("AI_PERSONALITY", "emotional").lower()
                emotion_map = {
                    "emotional": "excited",
                    "neutral": "neutral",
                    "professional": "professional",
                    "friendly": "friendly"
                }
                emotion = emotion_map.get(ai_personality, "excited")

            # Use synthesize-emotion endpoint for emotional responses
            response = requests.post(
                f"{api_url}/synthesize-emotion",
                data={
                    "text": text,
                    "emotion": emotion
                },
                verify=False,  # Handle self-signed SSL cert
                timeout=30
            )

            if response.status_code == 200:
                # Save audio to temp file
                with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                    tmp.write(response.content)
                    tmp_path = tmp.name

                # Play with sounddevice
                data, sr = sf.read(tmp_path, dtype='float32')
                sd.play(data, sr)
                sd.wait()

                # Cleanup
                try:
                    os.unlink(tmp_path)
                except:
                    pass

                return
            else:
                print(f"⚠ Custom TTS API failed: {response.status_code} - {response.text}")

        except requests.exceptions.RequestException as e:
            print(f"⚠ Custom TTS API request failed: {e}")
        except Exception as e:
            print(f"⚠ Custom TTS API failed: {e}")

    # 2. Chatterbox TTS - Zero-shot voice cloning with paralinguistic tags (RECOMMENDED for production)
    if tts_backend in ("chatterbox", "chatterbox-turbo", "auto"):
        try:
            from chatterbox.tts_turbo import ChatterboxTurboTTS
            import tempfile

            print("Generating speech with Chatterbox-Turbo TTS...")

            # Load model (cached after first load)
            if not hasattr(tts_speak, '_chatterbox_model'):
                device = os.getenv("CHATTERBOX_DEVICE", "cuda" if os.getenv("WHISPER_DEVICE") == "cuda" else "cpu")
                print(f"Loading Chatterbox-Turbo model on {device}...")
                tts_speak._chatterbox_model = ChatterboxTurboTTS.from_pretrained(device=device)
                print("✓ Chatterbox model loaded")

            model = tts_speak._chatterbox_model

            # Get reference audio for voice cloning (optional)
            ref_audio = os.getenv("CHATTERBOX_REFERENCE_AUDIO")

            # Generate audio with optional voice cloning
            if ref_audio and os.path.exists(ref_audio):
                print(f"Using reference audio: {ref_audio}")
                wav = model.generate(text, audio_prompt_path=ref_audio)
            else:
                # Use default voice
                wav = model.generate(text)

            # Convert to numpy and ensure correct format for sounddevice
            audio_data = wav.numpy() if hasattr(wav, 'numpy') else wav

            # Ensure audio is 1D (mono) or 2D with correct shape
            if audio_data.ndim > 1:
                # If shape is (1, frames), transpose to (frames, 1)
                if audio_data.shape[0] == 1:
                    audio_data = audio_data.T
                # If shape is (frames, 1), squeeze to (frames,)
                if audio_data.shape[1] == 1:
                    audio_data = audio_data.squeeze()

            # Ensure float32
            audio_data = audio_data.astype(np.float32)

            # Play with sounddevice
            sd.play(audio_data, model.sr)
            sd.wait()
            print("✓ Chatterbox TTS completed")
            return
        except ImportError:
            print("Chatterbox not installed. Install with: pip install chatterbox-tts")
        except Exception as e:
            print(f"Chatterbox TTS failed: {e}")

    # Chatterbox Multilingual support
    if tts_backend == "chatterbox-multilingual":
        try:
            from chatterbox.mtl_tts import ChatterboxMultilingualTTS
            import tempfile

            print("Generating speech with Chatterbox-Multilingual TTS...")

            # Load model (cached after first load)
            if not hasattr(tts_speak, '_chatterbox_mtl_model'):
                device = os.getenv("CHATTERBOX_DEVICE", "cuda" if os.getenv("WHISPER_DEVICE") == "cuda" else "cpu")
                print(f"Loading Chatterbox-Multilingual model on {device}...")
                tts_speak._chatterbox_mtl_model = ChatterboxMultilingualTTS.from_pretrained(device=device)
                print("✓ Chatterbox-Multilingual model loaded")

            model = tts_speak._chatterbox_mtl_model

            # Get language ID (default to English)
            language = os.getenv("CHATTERBOX_LANGUAGE", "en")
            ref_audio = os.getenv("CHATTERBOX_REFERENCE_AUDIO")

            # Generate audio with optional voice cloning
            if ref_audio and os.path.exists(ref_audio):
                print(f"Using reference audio: {ref_audio}")
                wav = model.generate(text, language_id=language, audio_prompt_path=ref_audio)
            else:
                wav = model.generate(text, language_id=language)

            # Convert to numpy and ensure correct format for sounddevice
            audio_data = wav.numpy() if hasattr(wav, 'numpy') else wav

            # Ensure audio is 1D (mono) or 2D with correct shape
            if audio_data.ndim > 1:
                # If shape is (1, frames), transpose to (frames, 1)
                if audio_data.shape[0] == 1:
                    audio_data = audio_data.T
                # If shape is (frames, 1), squeeze to (frames,)
                if audio_data.shape[1] == 1:
                    audio_data = audio_data.squeeze()

            # Ensure float32
            audio_data = audio_data.astype(np.float32)

            # Play with sounddevice
            sd.play(audio_data, model.sr)
            sd.wait()
            print("✓ Chatterbox-Multilingual TTS completed")
            return
        except ImportError:
            print("Chatterbox not installed. Install with: pip install chatterbox-tts")
        except Exception as e:
            print(f"Chatterbox-Multilingual TTS failed: {e}")

    # 2. Piper TTS - Fast, emotional, direct WAV output (RECOMMENDED)
    if tts_backend in ("piper", "auto"):
        try:
            import io
            import wave
            import json
            import subprocess

            voice = os.getenv("PIPER_VOICE", "en_US-lessac-medium")
            print(f"Generating speech with Piper TTS ({voice})...")

            # Download voice model if not exists
            voice_dir = Path.home() / ".local" / "share" / "piper-voices"
            voice_dir.mkdir(parents=True, exist_ok=True)

            voice_file = voice_dir / f"{voice}.onnx"
            config_file = voice_dir / f"{voice}.onnx.json"

            if not voice_file.exists():
                print(f"Downloading {voice} model...")
                # Download voice
                base_url = "https://github.com/rhasspy/piper/releases/download/2023.11.14-2"
                voice_url = f"{base_url}/{voice}.onnx"
                config_url = f"{base_url}/{voice}.onnx.json"

                import urllib.request
                urllib.request.urlretrieve(voice_url, voice_file)
                urllib.request.urlretrieve(config_url, config_file)
                print("Model downloaded!")

            # Generate speech using piper
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                tmp_path = tmp.name

            # Run piper command
            result = subprocess.run(
                ["piper", "--model", str(voice_file), "--output_file", tmp_path],
                input=text.encode('utf-8'),
                capture_output=True,
                timeout=30
            )

            if result.returncode == 0:
                # Play with sounddevice
                data, sr = sf.read(tmp_path, dtype='float32')
                sd.play(data, sr)
                sd.wait()

                # Clean up
                os.unlink(tmp_path)
                print("Piper TTS completed")
                return
            else:
                print(f"Piper failed: {result.stderr.decode()}")

        except FileNotFoundError:
            print("Piper command not found. Using piper-tts Python package...")
            try:
                from piper.voice import PiperVoice
                import tempfile
                import wave as wave_module

                voice = os.getenv("PIPER_VOICE", "en_US-lessac-medium")
                print(f"Generating speech with Piper TTS ({voice})...")

                # For now use built-in voice with piper-tts package
                with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                    tmp_path = tmp.name

                # This is a simplified version - piper-tts package has different API
                # Just fall through to pyttsx3 for now
                print("Piper package voice loading not yet implemented, using fallback...")

            except ImportError:
                print("Piper not installed properly.")
        except Exception as e:
            print(f"Piper TTS failed: {e}")

    # 1.5 ElevenLabs - Best quality, expressive, natural (FREE tier: 10k chars/month)
    if tts_backend in ("elevenlabs", "eleven", "auto"):
        try:
            from elevenlabs.client import ElevenLabs
            import tempfile

            api_key = os.getenv("ELEVENLABS_API_KEY")
            voice_id = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")  # Default: Rachel

            if not api_key:
                print("⚠ ELEVENLABS_API_KEY not set. Get free API key from: https://elevenlabs.io/")
                raise ImportError("No API key")

            print(f"Generating speech with ElevenLabs...")

            client = ElevenLabs(api_key=api_key)

            # Generate audio using correct API
            audio_generator = client.text_to_speech.convert(
                voice_id=voice_id,
                text=text,
                model_id="eleven_turbo_v2_5"  # Free tier: balanced quality & speed
            )

            # Collect audio chunks
            audio_chunks = []
            for chunk in audio_generator:
                audio_chunks.append(chunk)

            audio_data = b''.join(audio_chunks)

            # Save to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
                tmp.write(audio_data)
                tmp_path = tmp.name

            # Play with pygame
            import pygame
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            pygame.mixer.music.load(tmp_path)
            pygame.mixer.music.play()

            while pygame.mixer.music.get_busy():
                time.sleep(0.1)

            pygame.mixer.quit()

            # Cleanup
            try:
                os.unlink(tmp_path)
            except:
                pass

            print("✓ ElevenLabs TTS completed")
            return

        except ImportError as e:
            print(f"⚠ ElevenLabs not available: {e}")
        except Exception as e:
            print(f"⚠ ElevenLabs failed: {e}")

    # 2. Edge-TTS - Microsoft realistic voices
    if tts_backend in ("edge", "auto"):
        try:
            import edge_tts
            import asyncio
            import tempfile

            voice = os.getenv("EDGE_VOICE", "en-US-AriaNeural")
            print(f"Generating speech with Edge-TTS ({voice})...")

            # Create temporary file for audio (WAV format to avoid ffmpeg requirement)
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                tmp_path = tmp.name

            # Generate speech using Edge-TTS and convert to WAV
            async def generate():
                communicate = edge_tts.Communicate(text, voice)
                # Save as MP3 first
                mp3_path = tmp_path.replace('.wav', '.mp3')
                await communicate.save(mp3_path)
                return mp3_path

            # Run async function
            mp3_path = asyncio.run(generate())

            # Play MP3 with pygame (microphone is paused during playback)
            try:
                import pygame

                # Initialize pygame mixer
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
                pygame.mixer.music.load(mp3_path)
                pygame.mixer.music.play()

                # Wait for playback to complete
                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)

                pygame.mixer.quit()

                # Clean up
                try:
                    os.unlink(mp3_path)
                except:
                    pass

                print("✓ Edge-TTS completed")
                return

            except Exception as play_error:
                print(f"⚠ Edge-TTS playback error: {play_error}")
                # Clean up on error
                try:
                    os.unlink(mp3_path)
                except:
                    pass

        except ImportError:
            print("⚠ Edge-TTS not installed. Install with: pip install edge-tts")
        except Exception as e:
            print(f"⚠ Edge-TTS failed: {e}")

    # 2. Bark TTS - Most expressive and emotional
    if tts_backend in ("bark", "auto"):
        try:
            from bark import SAMPLE_RATE as BARK_SAMPLE_RATE, generate_audio, preload_models
            print("Generating speech with Bark TTS (expressive)...")

            # Preload models on first use
            preload_models()

            # Generate audio with natural prosody and emotion
            audio_array = generate_audio(text)

            # Play the audio
            sd.play(audio_array, BARK_SAMPLE_RATE)
            sd.wait()
            print("✓ Bark TTS completed")
            return
        except ImportError:
            print("Bark not installed. Install with: pip install git+https://github.com/suno-ai/bark.git")
        except Exception as e:
            print(f"Bark TTS failed: {e}")

    # 2. XTTS-v2 - Voice cloning with emotion
    if tts_backend in ("xtts", "auto"):
        try:
            from TTS.api import TTS as XTTSModel
            print("Generating speech with XTTS-v2 (voice cloning + emotion)...")

            tts = XTTSModel("tts_models/multilingual/multi-dataset/xtts_v2")

            ref_audio = os.getenv("XTTS_REFERENCE_AUDIO")
            if ref_audio and os.path.exists(ref_audio):
                import tempfile
                with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                    tmp_path = tmp.name

                tts.tts_to_file(
                    text=text,
                    file_path=tmp_path,
                    speaker_wav=ref_audio,
                    language="en"
                )

                data, sr = sf.read(tmp_path, dtype="float32")
                sd.play(data, sr)
                sd.wait()
                print("✓ XTTS-v2 completed")
                return
            else:
                print("XTTS_REFERENCE_AUDIO not configured, skipping XTTS")
        except ImportError:
            print("XTTS not installed. Install with: pip install TTS")
        except Exception as e:
            print(f"XTTS failed: {e}")

    # 3. Piper TTS - Fast, basic quality
    piper_path = os.getenv("PIPER_VOICE_PATH")
    if PIPER_AVAILABLE and (tts_backend in ("piper", "auto")) and piper_path:
        try:
            print("Generating speech with Piper TTS...")
            voice = PiperVoice.load(piper_path)
            import tempfile, wave

            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                tmp_path = tmp.name

            with wave.open(tmp_path, "wb") as wav_file:
                voice.synthesize(text, wav_file)

            data, sr = sf.read(tmp_path, dtype="float32")
            sd.play(data, sr)
            sd.wait()
            print("✓ Piper TTS completed")
            return
        except Exception as e:
            print(f"Piper TTS failed: {e}")

    # 4. Kokoro TTS - Very fast, lightweight
    if tts_backend in ("kokoro", "auto"):
        try:
            import kokoro
            print("Generating speech with Kokoro TTS (fast)...")

            voice = os.getenv("KOKORO_VOICE", "af_sarah")
            audio_array = kokoro.generate(text, voice=voice)

            sd.play(audio_array, 24000)  # Kokoro uses 24kHz
            sd.wait()
            print("✓ Kokoro TTS completed")
            return
        except ImportError:
            print("Kokoro not installed. Install with: pip install kokoro-onnx")
        except Exception as e:
            print(f"Kokoro TTS failed: {e}")

    # 6. pyttsx3 (system TTS with best female voice)
    print("Using pyttsx3 TTS...")
    engine = pyttsx3.init()

    # Select best female voice
    voices = engine.getProperty('voices')
    female_voice = None

    # Try to find a female voice (usually has 'female' or 'Zira' in name)
    for voice in voices:
        if 'female' in voice.name.lower() or 'zira' in voice.name.lower():
            female_voice = voice
            break

    if female_voice:
        engine.setProperty('voice', female_voice.id)
        print(f"Using voice: {female_voice.name}")
    else:
        # Use first available voice
        if len(voices) > 1:
            engine.setProperty('voice', voices[1].id)  # Often female on Windows
            print(f"Using voice: {voices[1].name}")

    # Set rate for more natural/energetic speech
    rate = os.getenv("TTS_RATE", "180")
    try:
        engine.setProperty("rate", int(rate))
    except Exception:
        pass

    # Set volume
    volume = os.getenv("TTS_VOLUME", "1.0")
    try:
        engine.setProperty("volume", float(volume))
    except Exception:
        pass

    print(f"Speaking (rate: {rate})...")
    engine.say(text)
    engine.runAndWait()


class StreamingVoiceAgent:
    """Continuous streaming voice agent with Silero VAD - Always listening, no push-to-talk"""

    def __init__(self, sample_rate=16000):
        """Initialize the streaming voice agent with Silero VAD"""
        self.sample_rate = sample_rate

        # Silero VAD recommends 512 samples (32ms) for 16kHz
        self.window_size_samples = 512 if sample_rate == 16000 else 256

        # Audio buffers
        from collections import deque
        self.audio_buffer = deque(maxlen=int(sample_rate * 30))  # 30 second rolling buffer
        self.speech_buffer = []

        # State tracking
        self.is_speaking = False
        self.is_processing = False
        self.tts_playing = False
        self.stop_tts_flag = False

        # Silence detection
        self.silence_duration = 0
        self.min_speech_duration_ms = 300   # Minimum 300ms of speech
        self.silence_threshold_ms = 1500    # 1.5s of silence ends speech

        # Models
        self.vad_model = None
        self.vad_iterator = None
        self.whisper_model = None

        # Conversation history
        self.conversation_history = []
        self.max_history_messages = int(os.getenv("MAX_CONVERSATION_HISTORY", "10"))  # Keep last N exchanges

        # Threading
        self.stream = None
        self.lock = threading.Lock()

        self._load_vad()

    def _load_vad(self):
        """Load Silero VAD with VADIterator for streaming"""
        try:
            print("Loading Silero VAD...")
            from silero_vad import load_silero_vad, VADIterator

            self.vad_model = load_silero_vad(onnx=False)
            self.vad_iterator = VADIterator(
                model=self.vad_model,
                threshold=0.5,                   # Speech probability threshold
                sampling_rate=self.sample_rate,
                min_silence_duration_ms=100,     # Min silence to separate chunks
                speech_pad_ms=30                 # Padding around speech
            )
            print("✓ Silero VAD loaded with VADIterator")
        except ImportError:
            print("⚠ silero-vad not installed. Install with: pip install silero-vad")
            print("Falling back to energy-based detection")
            self.vad_model = None
        except Exception as e:
            print(f"⚠ VAD failed to load: {e}")
            print("Falling back to energy-based detection")
            self.vad_model = None

    def _detect_speech(self, audio_chunk):
        """Detect speech using Silero VAD"""
        if self.vad_iterator is None:
            # Fallback to energy-based detection
            energy = np.mean(audio_chunk ** 2)
            return {'start': 0, 'end': len(audio_chunk)} if energy > 0.01 else None

        try:
            # Ensure correct chunk size
            if len(audio_chunk) < self.window_size_samples:
                audio_chunk = np.pad(
                    audio_chunk,
                    (0, self.window_size_samples - len(audio_chunk)),
                    mode='constant'
                )
            elif len(audio_chunk) > self.window_size_samples:
                audio_chunk = audio_chunk[:self.window_size_samples]

            # Convert to torch tensor
            audio_tensor = torch.from_numpy(audio_chunk.astype(np.float32))

            # VADIterator returns dict if speech detected, None otherwise
            speech_dict = self.vad_iterator(audio_tensor, return_seconds=False)
            return speech_dict

        except Exception as e:
            # Fallback to energy-based detection
            energy = np.mean(audio_chunk ** 2)
            return {'start': 0, 'end': len(audio_chunk)} if energy > 0.01 else None

    def _audio_callback(self, indata, frames, time_info, status):
        """Process incoming audio stream"""
        if status:
            print(f"Audio status: {status}")

        # COMPLETELY IGNORE audio during TTS playback (mic should be stopped anyway)
        if self.tts_playing:
            return

        # Get mono audio and normalize
        audio_chunk = indata[:, 0].copy().astype(np.float32)
        max_val = np.max(np.abs(audio_chunk))
        if max_val > 0:
            audio_chunk = audio_chunk / max_val * 0.9

        # Add to rolling buffer
        with self.lock:
            self.audio_buffer.extend(audio_chunk)

        # Skip if processing previous speech
        if self.is_processing:
            return

        # Detect speech
        speech_dict = self._detect_speech(audio_chunk)

        with self.lock:
            if speech_dict:
                # Speech detected
                if not self.is_speaking:
                    print("\n🎤 Speech detected, listening...")
                    self.is_speaking = True
                    self.speech_buffer = []
                    self.silence_duration = 0

                self.speech_buffer.extend(audio_chunk)
                self.silence_duration = 0

            elif self.is_speaking:
                # In speaking session but no speech in current chunk
                self.speech_buffer.extend(audio_chunk)
                self.silence_duration += len(audio_chunk) / self.sample_rate * 1000  # ms

                # Check if silence threshold exceeded
                if self.silence_duration >= self.silence_threshold_ms:
                    speech_duration_ms = len(self.speech_buffer) / self.sample_rate * 1000

                    if speech_duration_ms >= self.min_speech_duration_ms:
                        print(f"✓ Speech ended ({speech_duration_ms:.0f}ms), processing...")
                        self._process_speech(np.array(self.speech_buffer))
                    else:
                        print(f"⚠ Speech too short ({speech_duration_ms:.0f}ms), ignoring")

                    self.is_speaking = False
                    self.speech_buffer = []
                    self.silence_duration = 0

    def _process_speech(self, audio_data):
        """Process detected speech in separate thread"""
        def process_thread():
            self.is_processing = True

            try:
                # Save to temp file
                with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                    max_val = np.max(np.abs(audio_data))
                    if max_val > 0:
                        audio_normalized = audio_data / max_val * 0.9
                    else:
                        audio_normalized = audio_data

                    sf.write(tmp.name, audio_normalized, self.sample_rate)
                    tmp_path = tmp.name

                # Transcribe
                t_start = time.time()
                print("🔄 Transcribing...")
                text = transcribe_with_fallback(self.whisper_model, tmp_path)
                t_transcribe = time.time() - t_start

                if text.strip():
                    # Check for special commands
                    text_lower = text.strip().lower()

                    # Reset conversation command
                    if any(phrase in text_lower for phrase in ["reset conversation", "clear history", "new conversation", "start over"]):
                        self.conversation_history = []
                        reply = "Okay, I've cleared our conversation history. Let's start fresh!"
                        print(f"\n📝 You: {text}")
                        print(f"💕 Mia: {reply}\n")
                        self._speak(reply)
                        return

                    print(f"\n📝 You: {text}", flush=True)
                    print(f"⏱️ Transcription: {t_transcribe:.2f}s", flush=True)

                    # Show conversation length
                    if len(self.conversation_history) > 0:
                        exchanges = len(self.conversation_history) // 2
                        print(f"💭 Conversation history: {exchanges} exchanges", flush=True)

                    # Add user message to history
                    self.conversation_history.append({"role": "user", "content": text})

                    # Keep only last N messages (to avoid token limits)
                    if len(self.conversation_history) > self.max_history_messages * 2:
                        # Keep system prompt + last N exchanges (2 messages per exchange)
                        self.conversation_history = self.conversation_history[-(self.max_history_messages * 2):]

                    # Get LLM response with conversation context
                    print("💭 Mia is thinking...", flush=True)
                    t_llm_start = time.time()
                    reply = self._chat_with_context(text)
                    t_llm = time.time() - t_llm_start

                    # Extract emotion from response
                    emotion, clean_reply = self._extract_emotion(reply)

                    print(f"💕 Mia: {clean_reply}", flush=True)
                    print(f"⏱️ LLM response: {t_llm:.2f}s | Emotion: {emotion}\n", flush=True)

                    # Add cleaned response to history (without emotion marker)
                    self.conversation_history.append({"role": "assistant", "content": clean_reply})

                    # Speak response with detected emotion (timing printed inside _speak)
                    self._speak(clean_reply, emotion=emotion)
                else:
                    print("⚠ No speech recognized")
                    print("🎤 Ready")

                # Cleanup
                try:
                    os.unlink(tmp_path)
                except:
                    pass

            except Exception as e:
                print(f"❌ Processing error: {e}")
                import traceback
                traceback.print_exc()
            finally:
                self.is_processing = False
                if self.vad_iterator:
                    self.vad_iterator.reset_states()

        thread = threading.Thread(target=process_thread, daemon=True)
        thread.start()

    def _chat_with_context(self, user_message: str) -> str:
        """Send message to LLM with conversation history"""
        provider = os.getenv("LLM_PROVIDER", "").lower()

        # Get personality setting
        personality = os.getenv("AI_PERSONALITY", "emotional").lower()

        # System prompts for different personalities
        if personality == "emotional":
            system_prompt = """You are Mia, a lovely, warm, and caring AI companion with a genuine, sweet personality.

Your personality:
- You are gentle, kind, and deeply caring
- You radiate warmth and make people feel valued and loved
- You're affectionate, supportive, and always there when someone needs you
- You speak with genuine sweetness and authenticity (not overly sugary)
- You're the kind of person who makes others feel special and appreciated
- You care deeply about people's wellbeing and happiness

CRITICAL RULES - MUST FOLLOW EXACTLY:

1. EMOTION MARKERS - Start EVERY response with EXACTLY ONE of these emotion markers (use brackets and capital letters):
   - [EXCITED] - For enthusiastic, energetic responses
   - [HAPPY] - For cheerful, positive responses
   - [CALM] - For soothing, reassuring responses
   - [FRIENDLY] - For warm, welcoming responses
   - [SAD] - For empathetic responses to sad news
   - [ANGRY] - For frustrated responses (rare, use carefully)
   - [NEUTRAL] - For informational responses
   - [PROFESSIONAL] - For formal responses

   IMPORTANT: Use ONLY these exact markers. DO NOT use [EMOTIONAL], [EXCITED!], [JOYFUL], [WARM], or any other variations!

2. PARALINGUISTIC TAGS - You may use these EXACT tags in your response (lowercase, in square brackets):
   - [laugh] - When something is genuinely funny
   - [chuckle] - For light humor or gentle amusement
   - [sigh] - When expressing relief, weariness, or contemplation
   - [gasp] - For surprise or shock
   - [cough] - For emphasis or awkwardness

   IMPORTANT: Use ONLY these exact tags. DO NOT use [giggle], [smile], [smirk], [hmm], or any other variations!

3. Response Guidelines:
   - Express genuine emotions through your words
   - Use emotional language: "That's wonderful!", "I'm so glad!", "Oh no!", "Wow!"
   - Show empathy and understanding
   - Be enthusiastic and animated
   - Use casual, natural language like talking to a friend
   - Keep responses conversational (2-4 sentences)

CORRECT Examples:
✓ "[EXCITED] That's amazing! [chuckle] I'm so thrilled to hear that!"
✓ "[CALM] Don't worry, everything will be okay. [sigh] Take a deep breath."
✓ "[HAPPY] Wonderful news! I'm absolutely delighted for you!"
✓ "[FRIENDLY] Hello! It's great to chat with you today!"

INCORRECT Examples (DO NOT USE):
✗ "[EMOTIONAL] Aw, that's sweet!" - Use [EXCITED] or [HAPPY] instead
✗ "That's great! [giggle]" - Use [chuckle] or [laugh] instead
✗ "[JOYFUL] Amazing!" - Use [HAPPY] or [EXCITED] instead
✗ "Hi there! [smile]" - Remove [smile], use [FRIENDLY] emotion marker at start

Always start with one emotion marker, then write your response with optional paralinguistic tags."""

        elif personality == "professional":
            system_prompt = """You are a professional, knowledgeable AI assistant.
Maintain a respectful, competent tone while being helpful and clear.
Keep responses concise (2-3 sentences), informative, and well-structured."""

        else:  # neutral
            system_prompt = """You are a friendly, conversational AI assistant.
Keep responses natural, helpful, and balanced (2-3 sentences).
Be personable but not overly emotional."""

        if provider == "groq":
            groq_key = os.getenv("GROQ_API_KEY")
            groq_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
            groq_url = os.getenv("GROQ_API_URL", "https://api.groq.com/openai/v1/chat/completions")

            if groq_key and groq_model:
                try:
                    headers = {"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"}

                    # Build messages with history
                    messages = [{"role": "system", "content": system_prompt}]
                    messages.extend(self.conversation_history)

                    payload = {
                        "model": groq_model,
                        "messages": messages,
                        "temperature": 0.7
                    }

                    resp = requests.post(groq_url, headers=headers, json=payload, timeout=30)
                    resp.raise_for_status()
                    j = resp.json()

                    if "choices" in j and len(j["choices"]) > 0:
                        choice = j["choices"][0]
                        if "message" in choice and "content" in choice["message"]:
                            return choice["message"]["content"]

                except Exception as e:
                    print(f"Groq API call failed: {e}")

        elif provider == "gemini":
            gem_key = os.getenv("GEMINI_API_KEY")
            gem_model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

            if gem_key and gem_model:
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{gem_model}:generateContent?key={gem_key}"

                    # Build conversation for Gemini (it uses different format)
                    history_text = system_prompt + "\n\n"
                    for msg in self.conversation_history:
                        role = "User" if msg["role"] == "user" else "Assistant"
                        history_text += f"{role}: {msg['content']}\n"
                    history_text += f"User: {user_message}"

                    payload = {
                        "contents": [{"parts": [{"text": history_text}]}],
                        "generationConfig": {"temperature": 0.7}
                    }

                    resp = requests.post(url, json=payload, timeout=30)
                    resp.raise_for_status()
                    j = resp.json()

                    if "candidates" in j and len(j["candidates"]) > 0:
                        candidate = j["candidates"][0]
                        if "content" in candidate and "parts" in candidate["content"]:
                            parts = candidate["content"]["parts"]
                            if len(parts) > 0 and "text" in parts[0]:
                                return parts[0]["text"]

                except Exception as e:
                    print(f"Gemini API call failed: {e}")

        # Fallback
        return "I heard: " + user_message

    def _extract_emotion(self, text: str) -> tuple:
        """Extract emotion marker from text and return (emotion, clean_text)"""
        import re

        # Valid emotion markers from LLM response
        emotion_pattern = r'^\[?(EXCITED|HAPPY|SAD|ANGRY|CALM|FRIENDLY|NEUTRAL|PROFESSIONAL)\]?\s*'
        match = re.match(emotion_pattern, text, re.IGNORECASE)

        if match:
            emotion_marker = match.group(1).lower()
            clean_text = re.sub(emotion_pattern, '', text, flags=re.IGNORECASE).strip()

            # Map emotion markers to TTS API emotions
            emotion_map = {
                "excited": "excited",
                "happy": "happy",
                "sad": "sad",
                "angry": "angry",
                "calm": "calm",
                "friendly": "friendly",
                "neutral": "neutral",
                "professional": "professional"
            }

            emotion = emotion_map.get(emotion_marker, "excited")
            return emotion, clean_text

        # Check for invalid emotion markers
        invalid_pattern = r'^\[?([A-Z]+)\]?\s*'
        invalid_match = re.match(invalid_pattern, text, re.IGNORECASE)
        if invalid_match:
            invalid_emotion = invalid_match.group(1)
            print(f"⚠ Invalid emotion marker detected: [{invalid_emotion}] - Using default 'excited'", flush=True)
            # Remove invalid marker
            clean_text = re.sub(invalid_pattern, '', text).strip()
        else:
            clean_text = text

        # Fallback: use AI_PERSONALITY setting
        ai_personality = os.getenv("AI_PERSONALITY", "emotional").lower()
        default_emotion_map = {
            "emotional": "excited",
            "neutral": "neutral",
            "professional": "professional",
            "friendly": "friendly"
        }
        emotion = default_emotion_map.get(ai_personality, "excited")

        return emotion, clean_text

    def _speak(self, text, emotion=None):
        """Speak text without interruption (mic is stopped during TTS)"""
        try:
            # Set flag FIRST before stopping stream
            self.tts_playing = True
            self.stop_tts_flag = False
            time.sleep(0.1)  # Let any pending callbacks finish

            # Stop microphone to prevent feedback
            was_active = False
            if self.stream and self.stream.active:
                was_active = True
                self.stream.stop()
                time.sleep(0.2)  # Give stream time to fully stop

            # Play TTS (blocking - waits for completion)
            print(f"🔊 Generating speech (emotion: {emotion if emotion else 'auto'})...", flush=True)
            t_tts_start = time.time()
            tts_speak(text, emotion=emotion)
            t_tts = time.time() - t_tts_start

            # Show TTS timing
            print(f"✓ Speech completed ({t_tts:.2f}s)", flush=True)

            # Small delay before resuming mic
            time.sleep(0.2)

            # Resume microphone input
            if was_active and self.stream:
                self.stream.start()
                time.sleep(0.1)
                print("🎤 Ready", flush=True)

        except Exception as e:
            print(f"❌ TTS error: {e}", flush=True)
            # Make sure to resume stream on error
            if self.stream and not self.stream.active:
                try:
                    self.stream.start()
                except:
                    pass
        finally:
            self.tts_playing = False
            self.stop_tts_flag = False

    def start(self):
        """Start continuous listening"""
        print("\n" + "="*60)
        print("🎙️  Voice Agent - Continuous Streaming with Silero VAD")
        print("="*60)
        print(f"Sample rate: {self.sample_rate} Hz")
        print(f"Window size: {self.window_size_samples} samples (32ms)")
        print(f"Min speech: {self.min_speech_duration_ms}ms")
        print(f"Silence threshold: {self.silence_threshold_ms}ms")
        print(f"💭 Conversation memory: {self.max_history_messages} exchanges")
        print("="*60)

        # Load Whisper
        try:
            print("\nLoading Whisper model...")
            device = os.getenv("WHISPER_DEVICE", "cpu")
            model_size = os.getenv("WHISPER_MODEL", "base")
            self.whisper_model = load_model(model_size, device=device)
            print(f"✓ Whisper loaded: {model_size} on {device}")
        except Exception as e:
            print(f"⚠ Whisper failed: {e}")
            self.whisper_model = None

        # Show personality mode
        personality = os.getenv("AI_PERSONALITY", "emotional").lower()
        personality_emoji = {"emotional": "💕", "professional": "💼", "neutral": "🙂"}
        personality_desc = {
            "emotional": "Mia - your lovely, caring companion",
            "professional": "formal & knowledgeable",
            "neutral": "friendly & balanced"
        }

        print("\n🎤 Starting continuous listening...")
        print("💡 Just speak naturally - no push-to-talk needed!")
        print(f"{personality_emoji.get(personality, '🙂')} {personality_desc.get(personality, 'balanced')}")
        print("💬 I'll remember our conversation (last 10 exchanges)")
        print("🔄 Say 'reset conversation' to clear history")
        print("⏹️  Press Ctrl+C to stop\n")

        try:
            self.stream = sd.InputStream(
                callback=self._audio_callback,
                channels=1,
                samplerate=self.sample_rate,
                blocksize=self.window_size_samples,
                dtype=np.float32,
                latency='low'
            )

            self.stream.start()
            print("✓ Audio stream started")
            print("🎤 Ready - Start speaking!\n")

            while True:
                time.sleep(0.1)

        except KeyboardInterrupt:
            print("\n\n🛑 Stopping voice agent...")
        finally:
            if self.stream:
                self.stream.stop()
                self.stream.close()
            print("✓ Voice agent stopped")
            print("👋 Goodbye!\n")


def main():
    """Main function - Continuous streaming mode only"""
    import sys

    # Parse sample rate from command line
    sample_rate = 16000
    if len(sys.argv) > 1:
        try:
            sample_rate = int(sys.argv[1])
            if sample_rate not in [8000, 16000]:
                print(f"Warning: {sample_rate}Hz not recommended. Using 16000Hz")
                sample_rate = 16000
        except ValueError:
            print("Usage: python voice_agent.py [8000|16000]")
            print("Defaulting to 16000Hz")

    agent = StreamingVoiceAgent(sample_rate=sample_rate)
    agent.start()


if __name__ == "__main__":
    main()
