"""
Streaming Voice Agent with Modular Architecture (NO HTTP!)

Uses direct Python function calls to modular components:
- services/stt.py - Speech to Text
- services/llm.py - Language Model
- services/tts.py - Text to Speech
- agents/manager.py - Agent Management

SAME SPEED as original voice_agent.py!
"""
import os
import time
import threading
import tempfile
from collections import deque

import torch
import numpy as np
import sounddevice as sd
import soundfile as sf
from dotenv import load_dotenv
import re

# Import our modules - DIRECT FUNCTION CALLS!
from services import stt, llm, tts
from agents import manager

load_dotenv()

SAMPLE_RATE = 16000


class StreamingVoiceAgent:
    """Continuous streaming voice agent - Always listening with Silero VAD"""

    def __init__(self, agent_id="mia", sample_rate=16000):
        """Initialize the streaming voice agent"""
        self.agent_id = agent_id
        self.agent_name = "Agent"
        self.sample_rate = sample_rate

        # Silero VAD recommends 512 samples (32ms) for 16kHz
        self.window_size_samples = 512 if sample_rate == 16000 else 256

        # Audio buffers
        self.audio_buffer = deque(maxlen=int(sample_rate * 30))
        self.speech_buffer = []

        # State tracking
        self.is_speaking = False
        self.is_processing = False
        self.tts_playing = False
        self.stop_tts_flag = False

        # Silence detection
        self.silence_duration = 0
        self.min_speech_duration_ms = 300
        self.silence_threshold_ms = 1500

        # Models
        self.vad_model = None
        self.vad_iterator = None

        # Conversation history
        self.conversation_history = []
        self.max_history_messages = int(os.getenv("MAX_CONVERSATION_HISTORY", "10"))

        # Threading
        self.stream = None
        self.lock = threading.Lock()

        # Load agent info
        self._load_agent_info()
        self._load_vad()
        self._load_stt_model()

    def _load_agent_info(self):
        """Load agent information"""
        agent_data = manager.get_agent(self.agent_id)
        if agent_data:
            self.agent_name = agent_data.get('name', self.agent_id)
            print(f"✓ Agent loaded: {self.agent_name}")
        else:
            self.agent_name = self.agent_id

    def _load_vad(self):
        """Load Silero VAD"""
        try:
            print("Loading Silero VAD...")
            from silero_vad import load_silero_vad, VADIterator

            self.vad_model = load_silero_vad(onnx=False)
            self.vad_iterator = VADIterator(
                model=self.vad_model,
                threshold=0.5,
                sampling_rate=self.sample_rate,
                min_silence_duration_ms=100,
                speech_pad_ms=30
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

    def _load_stt_model(self):
        """Pre-load Whisper model"""
        print("Pre-loading Whisper model...")
        stt.load_model()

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

            # VADIterator returns dict if speech detected
            speech_dict = self.vad_iterator(audio_tensor, return_seconds=False)
            return speech_dict

        except Exception as e:
            print(f"VAD error: {e}", flush=True)
            return None

    def _audio_callback(self, indata, frames, time_info, status):
        """Audio callback - processes incoming audio chunks"""
        if status:
            print(f"Audio status: {status}", flush=True)

        # Skip if TTS is playing or processing
        if self.tts_playing or self.is_processing:
            return

        # Get audio chunk (mono)
        audio_chunk = indata[:, 0].copy()

        # Add to rolling buffer
        self.audio_buffer.extend(audio_chunk)

        # Detect speech
        speech_dict = self._detect_speech(audio_chunk)

        if speech_dict is not None:
            # Speech detected
            if not self.is_speaking:
                self.is_speaking = True
                self.speech_buffer = []
                self.silence_duration = 0
                print("\n🎤 Speech detected, listening...", flush=True)

            # Add to speech buffer
            self.speech_buffer.extend(audio_chunk)
            self.silence_duration = 0

        elif self.is_speaking:
            # In speech mode but no speech detected (silence)
            self.silence_duration += (len(audio_chunk) / self.sample_rate) * 1000

            # Still add to buffer during silence
            self.speech_buffer.extend(audio_chunk)

            # Check if silence threshold reached
            if self.silence_duration >= self.silence_threshold_ms:
                speech_duration_ms = (len(self.speech_buffer) / self.sample_rate) * 1000

                if speech_duration_ms >= self.min_speech_duration_ms:
                    # Valid speech detected
                    print(f"✓ Speech ended ({speech_duration_ms:.0f}ms), processing...", flush=True)
                    self._process_speech(np.array(self.speech_buffer))

                # Reset
                self.is_speaking = False
                self.speech_buffer = []
                self.silence_duration = 0

    def _process_speech(self, audio_data):
        """Process detected speech - DIRECT FUNCTION CALLS (NO HTTP!)"""
        if self.is_processing:
            return

        self.is_processing = True

        try:
            # Save audio to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                sf.write(tmp.name, audio_data, self.sample_rate)
                audio_file = tmp.name

            # 1. STT - DIRECT FUNCTION CALL!
            print("🔄 Transcribing...", flush=True)
            t_stt_start = time.time()

            stt_result = stt.transcribe_file(audio_file)  # DIRECT CALL!
            os.unlink(audio_file)

            t_stt = time.time() - t_stt_start

            if "error" in stt_result:
                print(f"❌ STT error: {stt_result['error']}\n", flush=True)
                return

            transcription = stt_result.get("text", "").strip()

            if not transcription:
                print("(empty transcription)\n", flush=True)
                return

            print(f"\n📝 You: {transcription}", flush=True)
            print(f"⏱️ Transcription: {t_stt:.2f}s", flush=True)

            # 2. LLM - DIRECT FUNCTION CALL!
            print(f"💭 {self.agent_name} is thinking...", flush=True)
            t_llm_start = time.time()

            llm_result = llm.chat(  # DIRECT CALL!
                message=transcription,
                agent_id=self.agent_id,
                history=self.conversation_history[-self.max_history_messages * 2:] if self.conversation_history else []
            )

            t_llm = time.time() - t_llm_start

            if "error" in llm_result:
                print(f"❌ LLM error: {llm_result['error']}\n", flush=True)
                return

            reply = llm_result.get("response", "")

            # Extract emotion
            emotion, clean_reply = self._extract_emotion(reply)

            print(f"💕 {self.agent_name}: {clean_reply}", flush=True)
            print(f"⏱️ LLM response: {t_llm:.2f}s | Emotion: {emotion}\n", flush=True)

            # Update conversation history
            self.conversation_history.append({"role": "user", "content": transcription})
            self.conversation_history.append({"role": "assistant", "content": clean_reply})

            # 3. TTS - DIRECT FUNCTION CALL!
            self._speak(clean_reply, emotion=emotion)

        except Exception as e:
            print(f"❌ Error: {e}\n", flush=True)
        finally:
            self.is_processing = False

    def _extract_emotion(self, text: str) -> tuple:
        """Extract emotion marker from text"""
        emotion_pattern = r'^\[?(EXCITED|HAPPY|SAD|ANGRY|CALM|FRIENDLY|NEUTRAL|PROFESSIONAL)\]?\s*'
        match = re.match(emotion_pattern, text, re.IGNORECASE)

        if match:
            emotion_marker = match.group(1).lower()
            clean_text = re.sub(emotion_pattern, '', text, flags=re.IGNORECASE).strip()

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

            return emotion_map.get(emotion_marker, "excited"), clean_text

        return "excited", text

    def _speak(self, text, emotion=None):
        """Speak text - DIRECT FUNCTION CALL!"""
        try:
            # Set flag FIRST
            self.tts_playing = True
            self.stop_tts_flag = False
            time.sleep(0.1)

            # Stop microphone
            was_active = False
            if self.stream and self.stream.active:
                was_active = True
                self.stream.stop()
                time.sleep(0.2)

            # Generate speech - DIRECT FUNCTION CALL!
            print(f"🔊 Generating speech (emotion: {emotion if emotion else 'auto'})...", flush=True)
            t_tts_start = time.time()

            tts.speak(text, emotion=emotion or "excited")  # DIRECT CALL!

            t_tts = time.time() - t_tts_start
            print(f"✓ TTS complete ({t_tts:.2f}s)\n", flush=True)

            # Small delay before resuming mic
            time.sleep(0.2)

            # Resume microphone
            if was_active and self.stream:
                self.stream.start()
                time.sleep(0.1)
                print("🎤 Ready - Listening again...\n", flush=True)

        except Exception as e:
            print(f"❌ TTS error: {e}\n", flush=True)
            # Resume stream on error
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
        print("\n🎤 Starting continuous listening...", flush=True)
        print("💡 Just speak naturally - no push-to-talk needed!", flush=True)
        print(f"💕 {self.agent_name} - your lovely, caring companion", flush=True)
        print(f"💬 I'll remember our conversation (last {self.max_history_messages} exchanges)", flush=True)
        print("🔄 Say 'reset conversation' to clear history", flush=True)
        print("⏹️  Press Ctrl+C to stop\n", flush=True)

        print("✓ Audio stream started", flush=True)
        print("🎤 Ready - Start speaking!\n", flush=True)

        try:
            # Start audio stream
            self.stream = sd.InputStream(
                channels=1,
                samplerate=self.sample_rate,
                blocksize=self.window_size_samples,
                callback=self._audio_callback
            )

            with self.stream:
                while True:
                    time.sleep(0.1)

        except KeyboardInterrupt:
            print("\n\n👋 Stopping...", flush=True)
        except Exception as e:
            print(f"\n❌ Error: {e}", flush=True)
        finally:
            if self.stream:
                self.stream.stop()
                self.stream.close()


def main():
    print("\n" + "="*70)
    print("  🎙️  STREAMING VOICE AGENT (Modular - NO HTTP!)")
    print("="*70)

    # Load agents
    print("\n📋 Available Agents:")
    agents = manager.list_agents()

    for i, agent in enumerate(agents, 1):
        emoji = agent.get('emoji', '')
        name = agent.get('name', '')
        desc = agent.get('description', '')
        print(f"   {i}. {emoji} {name} - {desc}")

    # Select agent
    print("\n" + "-"*70)
    choice = input("Select agent (1-3, or Enter for Mia): ").strip()
    if not choice:
        choice = "1"

    try:
        agent_index = int(choice) - 1
        if agent_index < 0 or agent_index >= len(agents):
            agent_index = 0

        selected_agent = agents[agent_index]
        agent_id = selected_agent['id']

        print(f"\n✓ Selected: {selected_agent.get('emoji', '')} {selected_agent.get('name', '')}")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        agent_id = "mia"

    # Start streaming agent
    agent = StreamingVoiceAgent(agent_id=agent_id, sample_rate=SAMPLE_RATE)
    agent.start()


if __name__ == "__main__":
    main()
