# Streaming Voice Agent with Silero VAD

A hands-free, continuous listening voice agent powered by **Silero VAD** for speech detection and **Chatterbox TTS** for natural voice synthesis.

## Features

✅ **No Push-to-Talk** - Always listening, just speak naturally
✅ **Silero VAD** - Enterprise-grade voice activity detection
✅ **Chatterbox TTS** - High-quality, expressive text-to-speech
✅ **Automatic Interruption** - Can interrupt AI mid-response
✅ **Real-time Processing** - Sub-second latency on CPU
✅ **Optimized Streaming** - Uses official VADIterator for stateful processing

## Quick Start

### 1. Activate Python 3.10 Environment

```bash
cd E:\Work-2\VoiceAgent\Backend\voice_agent
.\env_py310\Scripts\activate
```

### 2. Install Dependencies (if not done)

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

Edit `.env` file:

```bash
# TTS Backend - Choose Chatterbox for best quality
TTS_BACKEND=chatterbox

# Chatterbox Settings
CHATTERBOX_DEVICE=cpu
CHATTERBOX_REFERENCE_AUDIO=  # Optional: path to voice clone reference

# Whisper Settings
WHISPER_MODEL=base
WHISPER_DEVICE=cpu

# LLM Provider
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_key_here
```

### 4. Run the Streaming Agent

```bash
python streaming_voice_agent.py
```

Or for 8kHz sampling (lower quality, faster):

```bash
python streaming_voice_agent.py 8000
```

## How It Works

### Speech Detection with Silero VAD

The agent uses **Silero VAD v6.2** with `VADIterator` for optimal streaming performance:

- **Window Size**: 512 samples (32ms) for 16kHz audio
- **Threshold**: 0.5 speech probability
- **Min Speech**: 300ms minimum speech duration
- **Silence Threshold**: 1.5 seconds of silence ends speech

### Processing Pipeline

```
Microphone → Audio Stream → Silero VAD → Speech Detection
                                ↓
                          Speech Buffer
                                ↓
                         Whisper (STT)
                                ↓
                          LLM (Groq/Gemini)
                                ↓
                      Chatterbox TTS/Edge-TTS
                                ↓
                            Speakers
```

### Interruption Handling

The agent can be interrupted at any time:

1. User starts speaking while AI is talking
2. Silero VAD detects speech
3. TTS playback immediately stops
4. User's speech is recorded and processed
5. New response generated

## Configuration Options

### VAD Parameters

Edit `streaming_voice_agent.py` line 39-45:

```python
self.vad_iterator = VADIterator(
    model=self.vad_model,
    threshold=0.5,              # Lower = more sensitive (0.3-0.7)
    sampling_rate=self.sample_rate,
    min_silence_duration_ms=100,  # Min silence between chunks
    speech_pad_ms=30              # Padding around speech
)
```

### Speech Detection Tuning

Line 47-49:

```python
self.min_speech_duration_ms = 300   # Min speech length (ms)
self.silence_threshold_ms = 1500    # Silence to end speech (ms)
```

**Tips:**
- **Too sensitive?** Increase `threshold` to 0.6 or 0.7
- **Cutting off too early?** Increase `silence_threshold_ms` to 2000-2500
- **Not detecting speech?** Lower `threshold` to 0.3-0.4

### TTS Configuration

**Chatterbox TTS** (Recommended):
```bash
TTS_BACKEND=chatterbox
CHATTERBOX_DEVICE=cpu  # or cuda for GPU
```

**Edge TTS** (Free, fast):
```bash
TTS_BACKEND=edge
EDGE_VOICE=en-US-AriaNeural
```

**pyttsx3** (Offline fallback):
```bash
TTS_BACKEND=pyttsx3
```

## Voice Cloning (Optional)

To clone a specific voice with Chatterbox:

1. **Record reference audio**: 3-10 seconds of clear speech (WAV format)
2. **Save** to project directory: `reference_voice.wav`
3. **Update .env**:
   ```bash
   CHATTERBOX_REFERENCE_AUDIO=E:\Work-2\VoiceAgent\Backend\voice_agent\reference_voice.wav
   ```

The agent will now use the cloned voice for all responses!

## Paralinguistic Tags

Add emotion to responses using special tags:

```python
"Hi there [chuckle], how can I help?"
"Wait, what? [gasp] That's amazing!"
"Let me think [pause] about that."
```

Available tags: `[laugh]`, `[chuckle]`, `[gasp]`, `[cough]`, `[pause]`

## Performance Optimization

### CPU Mode (Default)
- **Latency**: 1-3 seconds per response
- **RAM**: ~4-6GB
- **Model**: Chatterbox-Turbo (350M params)

### GPU Mode (Faster)
```bash
WHISPER_DEVICE=cuda
CHATTERBOX_DEVICE=cuda
```

- **Latency**: Sub-200ms TTS generation
- **VRAM**: ~2-4GB
- **Requires**: NVIDIA GPU with CUDA

### Lighter Models

For slower machines:

```bash
# Lighter Whisper model
WHISPER_MODEL=tiny  # or base

# Use Edge-TTS instead of Chatterbox
TTS_BACKEND=edge
```

## Troubleshooting

### "No speech detected"
- Check microphone permissions
- Reduce `threshold` in VADIterator (line 41)
- Ensure microphone is default input device

### "Speech cutting off too early"
- Increase `silence_threshold_ms` (line 49)
- Increase `min_silence_duration_ms` (line 42)

### "Always listening but not responding"
- Check `GROQ_API_KEY` or `GEMINI_API_KEY` in `.env`
- Verify internet connection
- Check console for error messages

### "Chatterbox not working"
- Verify Python 3.10 environment is active
- Check `pip list | grep chatterbox` shows version 0.1.6
- Fallback to Edge-TTS: `TTS_BACKEND=edge`

### "Audio feedback/echo"
- Use headphones instead of speakers
- Reduce speaker volume
- Increase `threshold` to 0.6-0.7

## Technical Details

### Silero VAD

- **Version**: 6.2.0 (Latest as of Jan 2025)
- **Architecture**: Pre-trained LSTM-based VAD
- **Training**: 6000+ languages, diverse domains
- **Performance**: <1ms per 32ms chunk on single CPU thread
- **Supported Rates**: 8kHz, 16kHz

**Documentation**: https://github.com/snakers4/silero-vad

### Chatterbox TTS

- **Version**: 0.1.6
- **Model**: Chatterbox-Turbo (350M parameters)
- **Features**: Zero-shot voice cloning, paralinguistic tags
- **Latency**: Sub-200ms on GPU, 1-3s on CPU
- **Watermark**: Includes imperceptible Perth watermark

**Documentation**: https://github.com/resemble-ai/chatterbox

## Comparison: Streaming vs Push-to-Talk

| Feature | Streaming (New) | Push-to-Talk (Old) |
|---------|----------------|-------------------|
| Interaction | Hands-free | Manual button press |
| VAD | Silero VAD (enterprise) | Simple energy detection |
| Speech Start | Auto-detected | User initiated |
| Speech End | Auto-detected (1.5s silence) | Fixed 5s duration |
| Interruption | Yes, anytime | No |
| Latency | Real-time | Delayed (5s wait) |
| Use Case | Conversations | Commands |

## Scripts Summary

### `streaming_voice_agent.py` (NEW)
✅ Continuous listening with Silero VAD
✅ Automatic speech detection
✅ Interruption support
✅ Chatterbox TTS integration
**Recommended for**: Natural conversations

### `voice_agent.py` (LEGACY)
⚠️ Push-to-talk mode
⚠️ Fixed recording duration
⚠️ No interruption
**Recommended for**: Simple commands, testing

### `clean_streaming_vad.py` (OLD)
⚠️ Basic VAD implementation
⚠️ Uses torch.hub loading
⚠️ No VADIterator (stateless)
**Status**: Replaced by `streaming_voice_agent.py`

## Next Steps

1. **Fine-tune VAD sensitivity** for your environment
2. **Record reference audio** for voice cloning
3. **Test interruption** by speaking while AI responds
4. **Optimize for your hardware** (GPU vs CPU)
5. **Customize paralinguistic tags** in LLM prompts

## Support

- **Silero VAD Issues**: https://github.com/snakers4/silero-vad/issues
- **Chatterbox Issues**: https://github.com/resemble-ai/chatterbox/issues
- **Project Issues**: Create issue in this repository

---

**Built with:**
- Silero VAD 6.2.0
- Chatterbox TTS 0.1.6
- Faster Whisper 1.2.1
- Python 3.10

**Sources:**
- [Silero VAD GitHub](https://github.com/snakers4/silero-vad)
- [Silero VAD PyTorch Hub](https://pytorch.org/hub/snakers4_silero-vad_vad/)
- [Chatterbox GitHub](https://github.com/resemble-ai/chatterbox)
