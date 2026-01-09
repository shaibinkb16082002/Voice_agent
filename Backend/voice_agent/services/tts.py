"""TTS Module - Direct function calls (no HTTP)
EXACT COPY from original voice_agent.py tts_speak function
"""
import os
import tempfile
import requests
import numpy as np
import sounddevice as sd
import soundfile as sf
from dotenv import load_dotenv

# Suppress SSL warnings
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv()


def speak(text: str, emotion: str = None):
    """Speak text with emotion - EXACT COPY from original voice_agent.py

    Priority order:
    1. Custom ART TTS API - Chatterbox-based with emotion support
    2. Chatterbox TTS - Zero-shot voice cloning
    3. Piper TTS
    4. Kokoro TTS
    5. pyttsx3 - System fallback

    Args:
        text: Text to speak
        emotion: Emotion (excited, happy, sad, angry, calm, friendly, neutral, professional)
    """
    tts_backend = os.getenv("TTS_BACKEND", "auto").lower()

    # 1. Custom ART TTS API - Chatterbox-based (RECOMMENDED)
    if tts_backend in ("custom", "art", "art-tts", "auto"):
        try:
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

            # Use synthesize-emotion endpoint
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
                print(f"⚠ Custom TTS API failed: {response.status_code}")

        except requests.exceptions.RequestException as e:
            print(f"⚠ Custom TTS API request failed: {e}")
        except Exception as e:
            print(f"⚠ Custom TTS API failed: {e}")

    # 2. Chatterbox TTS - Zero-shot voice cloning
    if tts_backend in ("chatterbox", "chatterbox-turbo", "auto"):
        try:
            from chatterbox.tts_turbo import ChatterboxTurboTTS

            print("Generating speech with Chatterbox-Turbo TTS...")

            # Load model (cached after first load)
            if not hasattr(speak, '_chatterbox_model'):
                device = os.getenv("CHATTERBOX_DEVICE", "cuda" if os.getenv("WHISPER_DEVICE") == "cuda" else "cpu")
                print(f"Loading Chatterbox-Turbo model on {device}...")
                speak._chatterbox_model = ChatterboxTurboTTS.from_pretrained(device=device)
                print("✓ Chatterbox model loaded")

            model = speak._chatterbox_model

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

    # 3. Piper TTS - Fast, high quality
    if tts_backend in ("piper", "auto"):
        try:
            from pathlib import Path
            import subprocess

            voice = os.getenv("PIPER_VOICE", "en_US-lessac-medium")
            voice_dir = Path.home() / ".local" / "share" / "piper-voices"
            voice_file = voice_dir / f"{voice}.onnx"

            if voice_file.exists():
                print(f"Generating speech with Piper TTS ({voice})...")

                # Use piper CLI
                with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                    result = subprocess.run(
                        ["piper", "--model", str(voice_file), "--output_file", tmp.name],
                        input=text.encode('utf-8'),
                        capture_output=True,
                        timeout=30
                    )

                    if result.returncode == 0:
                        data, sr = sf.read(tmp.name, dtype='float32')
                        sd.play(data, sr)
                        sd.wait()
                        os.unlink(tmp.name)
                        print("✓ Piper TTS completed")
                        return

        except Exception as e:
            print(f"Piper TTS failed: {e}")

    # 4. Kokoro TTS - Fast, lightweight
    if tts_backend in ("kokoro", "auto"):
        try:
            import kokoro

            voice = os.getenv("KOKORO_VOICE", "af_sarah")
            print("Generating speech with Kokoro TTS (fast)...")

            audio_array = kokoro.generate(text, voice=voice)

            sd.play(audio_array, 24000)  # Kokoro uses 24kHz
            sd.wait()
            print("✓ Kokoro TTS completed")
            return
        except ImportError:
            print("Kokoro not installed. Install with: pip install kokoro-onnx")
        except Exception as e:
            print(f"Kokoro TTS failed: {e}")

    # 5. pyttsx3 - System fallback
    print("Using pyttsx3 TTS...")
    try:
        import pyttsx3

        engine = pyttsx3.init()

        # Select best female voice
        voices = engine.getProperty('voices')
        female_voice = None

        # Try to find a female voice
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
                engine.setProperty('voice', voices[1].id)
                print(f"Using voice: {voices[1].name}")

        # Set rate for more natural speech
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

    except Exception as e:
        print(f"pyttsx3 TTS failed: {e}")
