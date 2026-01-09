"""
Streaming Voice Agent with LangGraph Multi-Agent Orchestration

Uses LangGraph state machine for multi-agent routing:
- Receptionist: Entry point, greets and classifies intent
- HR Agent: Leave, policies, payroll queries
- IT Support: Tickets, VPN, technical issues
- Customer Care: General inquiries, feedback

Same streaming audio architecture as voice_agent_modular.py:
- Silero VAD for speech detection
- Continuous listening with audio callbacks
- Direct function calls to services (STT/TTS)
"""
import os
import time
import threading
import tempfile
import re
from collections import deque

import torch
import numpy as np
import sounddevice as sd
import soundfile as sf
from dotenv import load_dotenv

# Import services
from services import stt, tts

# Import LangGraph components
from voice_langgraph.state import create_initial_state
from voice_langgraph.graph import create_voice_agent_graph

load_dotenv()

SAMPLE_RATE = 16000


class LangGraphStreamingVoiceAgent:
    """Streaming voice agent with LangGraph multi-agent orchestration"""

    def __init__(self, sample_rate=16000):
        """Initialize the LangGraph streaming voice agent"""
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

        # LangGraph state machine
        self.graph = None
        self.state = None

        # Threading
        self.stream = None
        self.lock = threading.Lock()

        # Initialize
        self._load_vad()
        self._load_stt_model()
        self._initialize_graph()

    def _initialize_graph(self):
        """Initialize LangGraph state machine"""
        print("Initializing LangGraph multi-agent system...")

        # Create graph
        self.graph = create_voice_agent_graph()

        # Initialize persistent state
        self.state = create_initial_state()

        print("✓ LangGraph initialized")
        print("  - Receptionist (entry point)")
        print("  - HR Agent (leave, policies, payroll)")
        print("  - IT Support Agent (tickets, VPN, tech)")
        print("  - Customer Care Agent (general inquiries)")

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
        """Process detected speech using LangGraph orchestration"""
        if self.is_processing:
            return

        self.is_processing = True

        try:
            # Save audio to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                sf.write(tmp.name, audio_data, self.sample_rate)
                audio_file = tmp.name

            # 1. STT - Transcribe audio
            print("🔄 Transcribing...", flush=True)
            t_stt_start = time.time()

            stt_result = stt.transcribe_file(audio_file)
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

            # 2. LangGraph - Multi-agent orchestration
            print(f"💭 Processing with multi-agent system...", flush=True)
            t_graph_start = time.time()

            # Update state with new transcription
            self.state["transcription"] = transcription

            # Execute graph (one turn)
            result = self.graph.invoke(self.state)

            # Update persistent state with results
            self.state = result

            t_graph = time.time() - t_graph_start

            # Extract response
            current_agent = result.get("current_agent", "receptionist")
            response = result.get("current_agent_response", "")
            emotion = result.get("tts_emotion", "friendly")

            if not response:
                print("(no response generated)\n", flush=True)
                return

            # Clean emotion tags from response before speaking
            clean_response = self._remove_emotion_tags(response)

            print(f"🤖 {current_agent.upper()}: {clean_response}", flush=True)
            print(f"⏱️ Graph execution: {t_graph:.2f}s | Emotion: {emotion}\n", flush=True)

            # 3. TTS - Speak response
            self._speak(clean_response, emotion=emotion)

        except Exception as e:
            print(f"❌ Error: {e}\n", flush=True)
            import traceback
            traceback.print_exc()
        finally:
            self.is_processing = False

    def _remove_emotion_tags(self, text: str) -> str:
        """Remove emotion tags from text

        Args:
            text: Text with emotion tags like [HAPPY] or [FRIENDLY]

        Returns:
            Clean text without emotion tags
        """
        emotion_pattern = r'^\[?(EXCITED|HAPPY|SAD|ANGRY|CALM|FRIENDLY|NEUTRAL|PROFESSIONAL)\]?\s*'
        clean_text = re.sub(emotion_pattern, '', text, flags=re.IGNORECASE).strip()
        return clean_text

    def _speak(self, text, emotion=None):
        """Speak text using TTS service"""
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

            # Generate speech
            print(f"🔊 Generating speech (emotion: {emotion if emotion else 'auto'})...", flush=True)
            t_tts_start = time.time()

            tts.speak(text, emotion=emotion or "friendly")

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
        print(f"🤖 Multi-Agent Voice System:", flush=True)
        print("   📞 Receptionist - Greets and routes your request", flush=True)
        print("   👔 HR Agent - Leave, policies, payroll", flush=True)
        print("   💻 IT Support - Tickets, VPN, technical issues", flush=True)
        print("   🤝 Customer Care - General inquiries, feedback", flush=True)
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
    print("  🎙️  LANGGRAPH MULTI-AGENT VOICE SYSTEM")
    print("="*70)
    print("\nThis system uses LangGraph for intelligent routing:")
    print("  - Receptionist greets and classifies your intent")
    print("  - Automatically routes to specialist agents")
    print("  - Agents can transfer mid-conversation")
    print("  - Full conversation history preserved")
    print("\n" + "="*70 + "\n")

    # Start streaming agent
    agent = LangGraphStreamingVoiceAgent(sample_rate=SAMPLE_RATE)
    agent.start()


if __name__ == "__main__":
    main()
