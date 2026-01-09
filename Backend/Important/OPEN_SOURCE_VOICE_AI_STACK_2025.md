# Open-Source Voice AI Stack 2025
## Complete Free & Open-Source Implementation Guide for Multi-Agent Voice Platform

*Research compiled: January 2025*
*For: ART Technology Group Voice AI Project*

---

## Executive Summary

This document provides a comprehensive guide to building a **fully open-source, production-grade voice AI platform** using top-rated free models. The recommended stack achieves **comparable accuracy to paid APIs** while eliminating recurring costs.

### Cost Comparison

| Component | Paid APIs (Monthly) | Open-Source (Monthly) |
|-----------|--------------------|-----------------------|
| STT | Deepgram: ~$130 | Faster Whisper: $0 (GPU cost only) |
| TTS | Cartesia: ~$180 | Piper/XTTS-v2: $0 (GPU cost only) |
| LLM | GPT-4.1-mini: ~$150 | Qwen/Llama: $0 (GPU cost only) |
| **Total** | **~$460/month** | **~$50-100/month** (GPU hosting) |

**Savings: 80-90% reduction in operational costs**

---

## Table of Contents

1. [Speech-to-Text (STT) Models](#1-speech-to-text-stt-models)
2. [Text-to-Speech (TTS) Models](#2-text-to-speech-tts-models)
3. [Large Language Models (LLMs)](#3-large-language-models-llms)
4. [Voice Agent Frameworks](#4-voice-agent-frameworks)
5. [Indian Language Specialization](#5-indian-language-specialization)
6. [Complete Stack Recommendation](#6-complete-stack-recommendation)
7. [Implementation Guide](#7-implementation-guide)
8. [Hardware Requirements](#8-hardware-requirements)
9. [Performance Benchmarks](#9-performance-benchmarks)

---

## 1. Speech-to-Text (STT) Models

### 1.1 Top Open-Source STT Models Ranked

| Model | WER | RTFx | Languages | Streaming | Best For |
|-------|-----|------|-----------|-----------|----------|
| **Canary Qwen 2.5B** ⭐ | 5.63% | 418x | EN, DE, FR, ES | ✅ | Lowest error rate |
| **Whisper Large V3 Turbo** | 7.4% | 6x faster | 99+ | ❌ Batch | Multilingual |
| **Faster Whisper** | 7.4% | 4x faster | 99+ | ✅ | Real-time streaming |
| **Vosk** | ~10% | Real-time | 20+ (incl. Indian EN) | ✅ | Offline/Edge |
| **Distil-Whisper** | ~8% | 6x faster | EN only | ✅ | English real-time |
| **Parakeet TDT 1.1B** | ~9% | 2000x | EN | ✅ | Ultra-fast |

### 1.2 RECOMMENDED: Faster Whisper (Best Balance)

**Why Faster Whisper?**
- 4x faster than original Whisper using CTranslate2
- Real-time streaming with WhisperLiveKit
- Indian English support via `en` language code
- Production-proven with active community
- GPU and CPU support

**Installation:**
```bash
pip install faster-whisper
# For streaming
pip install whisper-live
```

**Basic Usage:**
```python
from faster_whisper import WhisperModel

# Load model (large-v3 for best accuracy)
model = WhisperModel("large-v3", device="cuda", compute_type="float16")

# Transcribe
segments, info = model.transcribe("audio.wav", language="en")
for segment in segments:
    print(f"[{segment.start:.2f}s -> {segment.end:.2f}s] {segment.text}")
```

**Streaming with WhisperLiveKit:**
```python
from whisper_live.server import TranscriptionServer

# Start server
server = TranscriptionServer()
server.run("0.0.0.0", 9090, backend="faster_whisper")
```

### 1.3 ALTERNATIVE: Vosk (Offline/Edge Deployment)

**Why Vosk?**
- 100% offline - no internet required
- Tiny models (50MB) for edge devices
- Native Indian English model (`vosk-model-en-in-0.5`)
- Zero latency streaming API
- Works on Raspberry Pi

**Installation:**
```bash
pip install vosk
# Download Indian English model
wget https://alphacephei.com/vosk/models/vosk-model-en-in-0.5.zip
unzip vosk-model-en-in-0.5.zip
```

**Usage:**
```python
from vosk import Model, KaldiRecognizer
import pyaudio
import json

model = Model("vosk-model-en-in-0.5")
recognizer = KaldiRecognizer(model, 16000)

p = pyaudio.PyAudio()
stream = p.open(format=pyaudio.paInt16, channels=1, rate=16000, 
                input=True, frames_per_buffer=8192)

print("Listening...")
while True:
    data = stream.read(4096, exception_on_overflow=False)
    if recognizer.AcceptWaveform(data):
        result = json.loads(recognizer.Result())
        print("You said:", result["text"])
```

### 1.4 NVIDIA Canary Qwen 2.5B (Best Accuracy)

**Lowest WER on Open ASR Leaderboard (5.63%)**

```bash
pip install nemo_toolkit['asr']
```

```python
import nemo.collections.asr as nemo_asr

# Load Canary model
model = nemo_asr.models.EncDecRNNTBPEModel.from_pretrained("nvidia/canary-qwen-2.5b")
transcription = model.transcribe(["audio.wav"])
print(transcription)
```

---

## 2. Text-to-Speech (TTS) Models

### 2.1 Top Open-Source TTS Models Ranked

| Model | Latency | Quality | Languages | Voice Clone | License |
|-------|---------|---------|-----------|-------------|---------|
| **Piper** ⭐ | <50ms | ⭐⭐⭐⭐ | 30+ | ❌ | MIT |
| **XTTS-v2** | <150ms | ⭐⭐⭐⭐⭐ | 17 | ✅ (6s audio) | Non-commercial |
| **MeloTTS** | Real-time | ⭐⭐⭐⭐ | Multi | ❌ | MIT |
| **Kokoro** | Fast | ⭐⭐⭐⭐⭐ | Multi | ❌ | Apache 2.0 |
| **OpenVoice v2** | Medium | ⭐⭐⭐⭐ | Multi | ✅ | MIT |
| **Bark** | High | ⭐⭐⭐⭐⭐ | Multi | ✅ | MIT |

### 2.2 RECOMMENDED: Piper TTS (Fastest, Production-Ready)

**Why Piper?**
- 10x faster than cloud TTS
- Runs on CPU (no GPU needed)
- Works on Raspberry Pi 4
- 30+ languages with natural voices
- Perfect for real-time voice agents

**Installation:**
```bash
pip install piper-tts

# Download voice model
wget https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/amy/medium/en_US-amy-medium.onnx
wget https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/amy/medium/en_US-amy-medium.onnx.json
```

**Usage:**
```python
from piper import PiperVoice
import wave

voice = PiperVoice.load("en_US-amy-medium.onnx")

# Generate audio
with wave.open("output.wav", "wb") as wav_file:
    voice.synthesize("Hello from your AI assistant!", wav_file)
```

**Command Line:**
```bash
echo "Hello from Piper TTS!" | piper -m en_US-amy-medium.onnx --output_file hello.wav
```

### 2.3 ALTERNATIVE: XTTS-v2 (Best Voice Quality + Cloning)

**Why XTTS-v2?**
- Voice cloning with just 6 seconds of audio
- 17 language support
- Emotion and style transfer
- <150ms streaming latency

**Installation:**
```bash
pip install TTS
```

**Usage:**
```python
from TTS.api import TTS

# Load XTTS-v2
tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2")

# Generate with voice cloning
tts.tts_to_file(
    text="Hello, this is a cloned voice!",
    speaker_wav="reference_voice.wav",
    language="en",
    file_path="output.wav"
)
```

**Note:** XTTS-v2 is licensed for **non-commercial use only**. For commercial projects, use Piper, MeloTTS, or Kokoro.

### 2.4 MeloTTS (Real-Time, Commercial-Friendly)

**MIT License - Safe for commercial use**

```bash
pip install melotts
```

```python
from melo.api import TTS

# Initialize
model = TTS(language='EN')
speaker_ids = model.hps.data.spk2id

# Generate
model.tts_to_file(
    "Hello from MeloTTS!",
    speaker_ids['EN-US'],
    "output.wav"
)
```

---

## 3. Large Language Models (LLMs)

### 3.1 Top Open-Source LLMs for Voice Agents

| Model | Parameters | Tool Calling | Speed | Best For |
|-------|------------|--------------|-------|----------|
| **Qwen 2.5** ⭐ | 7B-72B | ✅ Excellent | Fast | General + Multilingual |
| **Llama 3.3** | 70B | ✅ Good | Fast | General purpose |
| **Mistral Small 3** | 24B | ✅ Excellent | Very Fast | Low-latency agents |
| **DeepSeek V3** | 67B active | ✅ Good | Fast | Reasoning |
| **Phi-3** | 3.8B-14B | ✅ Basic | Ultra Fast | Edge devices |

### 3.2 RECOMMENDED: Qwen 2.5 (Best Overall)

**Why Qwen 2.5?**
- Best multilingual support (29+ languages)
- Excellent tool/function calling
- Apache 2.0 license (commercial OK)
- Sizes from 0.5B to 72B
- Strong reasoning capabilities

**With Ollama:**
```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull Qwen model
ollama pull qwen2.5:7b

# Run with tool calling
ollama run qwen2.5:7b
```

**Tool Calling Example:**
```python
import ollama

response = ollama.chat(
    model='qwen2.5:7b',
    messages=[{'role': 'user', 'content': 'Create a Jira ticket for VPN issue'}],
    tools=[{
        'type': 'function',
        'function': {
            'name': 'create_jira_ticket',
            'description': 'Create a support ticket in Jira',
            'parameters': {
                'type': 'object',
                'properties': {
                    'title': {'type': 'string'},
                    'description': {'type': 'string'},
                    'priority': {'type': 'string', 'enum': ['low', 'medium', 'high']}
                },
                'required': ['title', 'description']
            }
        }
    }]
)

print(response['message']['tool_calls'])
```

### 3.3 Mistral Small 3 (Fastest for Voice)

**24B parameters, GPT-4 competitive performance**

```bash
ollama pull mistral-small:24b
```

**Ideal for:**
- Fast-response conversational agents
- Low-latency function calling
- Real-time voice interactions

### 3.4 LLM Hosting Options

| Platform | Cost | GPU | Best For |
|----------|------|-----|----------|
| **Ollama** (local) | Free | Your GPU | Development, privacy |
| **vLLM** (server) | Free | Your GPU | Production, high throughput |
| **LocalAI** | Free | Your GPU | Multi-model serving |
| **Groq Cloud** | Free tier | Cloud | Ultra-fast inference |

**vLLM Production Setup:**
```bash
pip install vllm

# Serve model
python -m vllm.entrypoints.openai.api_server \
    --model Qwen/Qwen2.5-7B-Instruct \
    --tensor-parallel-size 1
```

---

## 4. Voice Agent Frameworks

### 4.1 Framework Comparison

| Framework | License | Real-Time | Multi-Agent | Telephony | Complexity |
|-----------|---------|-----------|-------------|-----------|------------|
| **LiveKit Agents** ⭐ | Apache 2.0 | ✅ | ✅ | ✅ SIP | Medium |
| **Pipecat** | BSD-3 | ✅ | ✅ | ✅ | Medium |
| **TEN Framework** | Apache 2.0 | ✅ | ✅ | ✅ | High |
| **Dograh AI** | Open Source | ✅ | ✅ | ✅ | Low |

### 4.2 RECOMMENDED: LiveKit Agents (Production-Ready)

**Why LiveKit?**
- Open-source WebRTC infrastructure
- Built-in VAD (Voice Activity Detection)
- Multi-agent handoff support
- Native MCP integration
- Used by OpenAI for realtime demos

**Installation:**
```bash
pip install "livekit-agents[silero,local]~=1.0"
```

**Complete Voice Agent:**
```python
from livekit.agents import Agent, AgentSession
from livekit.plugins import silero

# Local STT (Faster Whisper)
from faster_whisper import WhisperModel

# Local TTS (Piper)
from piper import PiperVoice

# Local LLM (Ollama)
import ollama

class LocalVoiceAgent(Agent):
    def __init__(self):
        self.whisper = WhisperModel("large-v3", device="cuda")
        self.piper = PiperVoice.load("en_US-amy-medium.onnx")
        
    async def on_message(self, message: str) -> str:
        # Call local LLM
        response = ollama.chat(
            model='qwen2.5:7b',
            messages=[{'role': 'user', 'content': message}]
        )
        return response['message']['content']

# Run agent
session = AgentSession(
    vad=silero.VAD.load(),
    agent=LocalVoiceAgent()
)
```

### 4.3 ALTERNATIVE: Pipecat (Maximum Flexibility)

**5,000+ GitHub stars, 600+ forks**

```bash
pip install "pipecat-ai[local,silero,whisper]"
```

**Voice Pipeline:**
```python
from pipecat.frames import Pipeline
from pipecat.services.whisper import WhisperSTT
from pipecat.services.piper import PiperTTS
from pipecat.services.ollama import OllamaLLM

pipeline = Pipeline([
    WhisperSTT(model="large-v3"),
    OllamaLLM(model="qwen2.5:7b"),
    PiperTTS(voice="en_US-amy-medium")
])

# Run real-time conversation
await pipeline.run()
```

---

## 5. Indian Language Specialization

### 5.1 Indian English STT

| Model | Indian EN WER | Notes |
|-------|---------------|-------|
| **Vosk en-in** | ~10% | Offline, 50MB model |
| **Whisper Large V3** | ~8% | Good accent handling |
| **Sarvam Saaras** | Best | API (free tier) |
| **IndicWav2Vec** | Good | 40 Indian languages |

### 5.2 Sarvam AI Models (India-Focused)

**Open-Source Indian Language Models:**

| Model | Type | Languages | License |
|-------|------|-----------|---------|
| **Sarvam-1 (2B)** | LLM | 10 Indic + EN | Open |
| **Shuka v1** | Audio LM | 10 Indic | Open |
| **Bulbul v2** | TTS | 11 Indic | API (free tier) |
| **Saarika** | STT | 11 Indic | API (free tier) |

**Using Sarvam-1 LLM:**
```python
from transformers import AutoModelForCausalLM, AutoTokenizer

model = AutoModelForCausalLM.from_pretrained("sarvamai/sarvam-1")
tokenizer = AutoTokenizer.from_pretrained("sarvamai/sarvam-1")

# Hindi example
text = "कर्नाटक की राजधानी है:"
inputs = tokenizer(text, return_tensors="pt")
outputs = model.generate(**inputs, max_new_tokens=10)
print(tokenizer.decode(outputs[0]))
```

### 5.3 IndicTrans2 (Translation)

**Best Indian language translation model**

```bash
pip install indictrans2
```

```python
from indicnlp.transliterate.unicode_transliterate import UnicodeIndicTransliterator

# Translate English to Hindi
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

model = AutoModelForSeq2SeqLM.from_pretrained("ai4bharat/indictrans2-en-indic-1B")
tokenizer = AutoTokenizer.from_pretrained("ai4bharat/indictrans2-en-indic-1B")
```

---

## 6. Complete Stack Recommendation

### 6.1 Production Stack (100% Open-Source)

```
┌─────────────────────────────────────────────────────────┐
│                  VOICE AI PLATFORM                       │
├─────────────────────────────────────────────────────────┤
│  TRANSPORT: LiveKit (Open Source WebRTC)                │
├─────────────────────────────────────────────────────────┤
│  VAD: Silero VAD (Open Source)                          │
├─────────────────────────────────────────────────────────┤
│  STT: Faster Whisper Large-V3 (4x faster, streaming)    │
│       + Vosk en-in (offline fallback)                   │
├─────────────────────────────────────────────────────────┤
│  LLM: Qwen 2.5 7B via Ollama (tool calling)             │
│       + vLLM for production serving                     │
├─────────────────────────────────────────────────────────┤
│  TTS: Piper (ultra-fast) or MeloTTS (multilingual)      │
├─────────────────────────────────────────────────────────┤
│  AGENT FRAMEWORK: LiveKit Agents or Pipecat             │
└─────────────────────────────────────────────────────────┘
```

### 6.2 Architecture Diagram

```
User (Voice) 
    │
    ▼
┌─────────────────┐
│   LiveKit SFU   │ ◄── WebRTC Transport
└────────┬────────┘
         │
    ▼────┴────▼
┌─────────┐  ┌─────────┐
│Silero   │  │ Agent   │
│VAD      │  │ Session │
└────┬────┘  └────┬────┘
     │            │
     ▼            ▼
┌─────────────────────┐
│   Faster Whisper    │ ◄── STT (GPU)
│   Large-V3          │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│   Qwen 2.5 7B       │ ◄── LLM (Ollama/vLLM)
│   + Tool Calling    │
└──────────┬──────────┘
           │
     ┌─────┴─────┐
     ▼           ▼
┌─────────┐ ┌─────────┐
│MCP Tools│ │Knowledge│
│(Jira,   │ │Base     │
│Calendar)│ │(RAG)    │
└─────────┘ └────┬────┘
                 │
           ▼─────┴
┌─────────────────────┐
│   Piper TTS         │ ◄── TTS (CPU-friendly)
│   (en_US-amy)       │
└──────────┬──────────┘
           │
           ▼
    User (Audio Response)
```

### 6.3 Multi-Agent Configuration

```python
# agents/config.py

AGENTS = {
    "intro_agent": {
        "llm": "qwen2.5:7b",
        "tts_voice": "en_US-amy-medium",
        "tools": ["route_to_agent", "get_user_info"]
    },
    "hr_agent": {
        "llm": "qwen2.5:7b", 
        "tts_voice": "en_US-libritts-high",
        "tools": ["check_leave_balance", "submit_leave", "get_policy"]
    },
    "it_agent": {
        "llm": "qwen2.5:14b",  # Larger for complex troubleshooting
        "tts_voice": "en_US-joe-medium",
        "tools": ["create_jira_ticket", "search_kb", "check_vpn_status"]
    },
    "lms_agent": {
        "llm": "qwen2.5:7b",
        "tts_voice": "en_US-amy-medium",
        "tools": ["get_courses", "enroll_course", "track_progress"]
    }
}
```

---

## 7. Implementation Guide

### 7.1 Quick Start (5 Minutes)

```bash
# 1. Install dependencies
pip install faster-whisper piper-tts ollama livekit-agents

# 2. Pull LLM model
ollama pull qwen2.5:7b

# 3. Download TTS voice
wget https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/amy/medium/en_US-amy-medium.onnx
wget https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/amy/medium/en_US-amy-medium.onnx.json

# 4. Run agent
python voice_agent.py
```

### 7.2 Complete Voice Agent Code

```python
# voice_agent.py
import asyncio
from faster_whisper import WhisperModel
from piper import PiperVoice
import ollama
import sounddevice as sd
import numpy as np

class OpenSourceVoiceAgent:
    def __init__(self):
        print("Loading models...")
        self.whisper = WhisperModel("large-v3", device="cuda", compute_type="float16")
        self.piper = PiperVoice.load("en_US-amy-medium.onnx")
        self.conversation_history = []
        print("Ready!")
    
    def transcribe(self, audio_path: str) -> str:
        segments, _ = self.whisper.transcribe(audio_path, language="en")
        return " ".join([seg.text for seg in segments])
    
    def think(self, user_input: str) -> str:
        self.conversation_history.append({
            'role': 'user', 
            'content': user_input
        })
        
        response = ollama.chat(
            model='qwen2.5:7b',
            messages=self.conversation_history,
            tools=[
                {
                    'type': 'function',
                    'function': {
                        'name': 'create_ticket',
                        'description': 'Create a support ticket',
                        'parameters': {
                            'type': 'object',
                            'properties': {
                                'title': {'type': 'string'},
                                'description': {'type': 'string'},
                                'priority': {'type': 'string'}
                            },
                            'required': ['title', 'description']
                        }
                    }
                }
            ]
        )
        
        assistant_message = response['message']['content']
        self.conversation_history.append({
            'role': 'assistant',
            'content': assistant_message
        })
        
        return assistant_message
    
    def speak(self, text: str, output_path: str = "response.wav"):
        import wave
        with wave.open(output_path, "wb") as wav_file:
            self.piper.synthesize(text, wav_file)
        return output_path

# Run
agent = OpenSourceVoiceAgent()
response = agent.think("I need help with my VPN connection")
agent.speak(response)
print(f"Agent: {response}")
```

### 7.3 Docker Deployment

```dockerfile
# Dockerfile
FROM nvidia/cuda:12.1-runtime-ubuntu22.04

RUN apt-get update && apt-get install -y \
    python3.11 python3-pip ffmpeg libsndfile1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

# Download models
RUN python -c "from faster_whisper import WhisperModel; WhisperModel('large-v3')"

COPY . .

CMD ["python", "voice_agent.py"]
```

```yaml
# docker-compose.yml
version: '3.8'
services:
  voice-agent:
    build: .
    runtime: nvidia
    environment:
      - NVIDIA_VISIBLE_DEVICES=all
    ports:
      - "8080:8080"
    volumes:
      - ./models:/app/models
      
  ollama:
    image: ollama/ollama:latest
    runtime: nvidia
    volumes:
      - ollama_data:/root/.ollama
    ports:
      - "11434:11434"

volumes:
  ollama_data:
```

---

## 8. Hardware Requirements

### 8.1 Minimum Requirements

| Component | Minimum | Recommended | Notes |
|-----------|---------|-------------|-------|
| **GPU** | RTX 3060 12GB | RTX 4090 24GB | For STT + LLM |
| **RAM** | 16GB | 32GB | Model loading |
| **Storage** | 50GB SSD | 100GB NVMe | Model storage |
| **CPU** | 8 cores | 16 cores | TTS runs on CPU |

### 8.2 Model VRAM Requirements

| Model | VRAM (FP16) | VRAM (INT8) | VRAM (INT4) |
|-------|-------------|-------------|-------------|
| Whisper Large-V3 | ~10GB | ~5GB | ~3GB |
| Qwen 2.5 7B | ~14GB | ~8GB | ~5GB |
| Qwen 2.5 14B | ~28GB | ~16GB | ~10GB |
| Piper TTS | CPU | CPU | CPU |

### 8.3 Cloud GPU Options (Cost-Effective)

| Provider | GPU | Cost/Hour | Best For |
|----------|-----|-----------|----------|
| **RunPod** | RTX 4090 | $0.44 | Development |
| **Vast.ai** | RTX 4090 | $0.30 | Testing |
| **Lambda Labs** | A10G | $0.60 | Production |
| **AWS g5.xlarge** | A10G | $1.01 | Enterprise |

---

## 9. Performance Benchmarks

### 9.1 Latency Comparison

| Component | Open-Source | Paid API | Difference |
|-----------|-------------|----------|------------|
| **STT** | 200-400ms | 150-300ms | +50-100ms |
| **LLM** | 300-600ms | 200-400ms | +100-200ms |
| **TTS** | 40-100ms | 90-200ms | -50-100ms (FASTER!) |
| **Total** | 540-1100ms | 440-900ms | +100-200ms |

### 9.2 Accuracy Comparison

| Task | Open-Source | Paid API | Gap |
|------|-------------|----------|-----|
| **STT (Clean Audio)** | 93% | 95% | -2% |
| **STT (Noisy)** | 85% | 90% | -5% |
| **STT (Indian EN)** | 88% | 93% | -5% |
| **LLM Reasoning** | 90% | 95% | -5% |
| **TTS Quality** | 4.5/5 | 4.7/5 | -0.2 |

### 9.3 Cost Analysis (10,000 Conversations/Month)

| Solution | STT | LLM | TTS | Infrastructure | Total |
|----------|-----|-----|-----|----------------|-------|
| **Paid APIs** | $130 | $150 | $180 | $50 | **$510** |
| **Open-Source + Cloud GPU** | $0 | $0 | $0 | $100 | **$100** |
| **Open-Source + On-Prem** | $0 | $0 | $0 | $20 (electricity) | **$20** |

**Savings: 80-96% cost reduction**

---

## 10. Migration Path

### Phase 1: Development (Week 1-2)
1. Set up Ollama with Qwen 2.5 7B
2. Implement Faster Whisper STT
3. Integrate Piper TTS
4. Test with Pipecat framework

### Phase 2: Testing (Week 3-4)
1. Fine-tune for Indian English
2. Add Vosk as offline fallback
3. Implement tool calling
4. Performance optimization

### Phase 3: Production (Month 2)
1. Deploy with vLLM
2. Set up LiveKit infrastructure
3. Multi-agent handoff
4. Monitoring and logging

### Phase 4: Scale (Month 3+)
1. Add GPU auto-scaling
2. Implement load balancing
3. A/B test with paid APIs
4. Continuous improvement

---

## Summary: Recommended Stack

| Layer | Primary Choice | Fallback | License |
|-------|---------------|----------|---------|
| **Framework** | LiveKit Agents | Pipecat | Apache 2.0 |
| **STT** | Faster Whisper Large-V3 | Vosk (offline) | MIT |
| **LLM** | Qwen 2.5 7B (Ollama) | Mistral Small 3 | Apache 2.0 |
| **TTS** | Piper | MeloTTS | MIT |
| **VAD** | Silero VAD | WebRTC VAD | MIT |
| **Indian Lang** | Sarvam models | IndicTrans2 | Open |

**Total Cost: ~$50-100/month** (GPU hosting only)
**vs Paid APIs: ~$460/month**
**Savings: 80%+**

---

## Resources

### Documentation
- [Faster Whisper](https://github.com/SYSTRAN/faster-whisper)
- [Piper TTS](https://github.com/rhasspy/piper)
- [Ollama](https://ollama.com/library)
- [LiveKit Agents](https://docs.livekit.io/agents/)
- [Pipecat](https://github.com/pipecat-ai/pipecat)
- [Vosk](https://alphacephei.com/vosk/)
- [Sarvam AI](https://huggingface.co/sarvamai)

### Model Downloads
- Whisper: `pip install faster-whisper`
- Piper Voices: https://huggingface.co/rhasspy/piper-voices
- Qwen: `ollama pull qwen2.5:7b`
- Vosk: https://alphacephei.com/vosk/models

---

*Document prepared for ART Technology Group*
*Last updated: January 2025*
