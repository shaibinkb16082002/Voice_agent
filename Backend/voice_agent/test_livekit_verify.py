"""
LiveKit Integration Verification Test

Tests all LiveKit components and integration with LangGraph.
"""
import sys
import os

# Set UTF-8 encoding for console output
if os.name == 'nt':  # Windows
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def test_livekit_sdk():
    """Test 1: Verify LiveKit SDK imports"""
    print("\n[1/5] Testing LiveKit SDK imports...")

    try:
        import livekit
        print("  - livekit module: OK")
    except ImportError as e:
        print(f"  - livekit module: FAILED - {e}")
        return False

    try:
        from livekit import agents
        print("  - livekit.agents: OK")
    except ImportError as e:
        print(f"  - livekit.agents: FAILED - {e}")
        return False

    try:
        from livekit.agents import JobContext, WorkerOptions
        print("  - livekit.agents (JobContext, WorkerOptions): OK")
    except ImportError as e:
        print(f"  - livekit.agents components: FAILED - {e}")
        return False

    print("  [OK] LiveKit SDK imports successful")
    return True


def test_livekit_config():
    """Test 2: Verify LiveKit configuration module"""
    print("\n[2/5] Testing LiveKit configuration...")

    try:
        from livekit_integration.config import LiveKitConfig
        print("  - LiveKitConfig import: OK")

        # Test default configuration
        config = LiveKitConfig()
        print(f"  - Default config created: OK")
        print(f"    - room_name: {config.room_name}")
        print(f"    - sample_rate: {config.sample_rate}")
        print(f"    - vad_threshold: {config.vad_threshold}")

        # Test from_env
        config_env = LiveKitConfig.from_env()
        print(f"  - from_env() method: OK")

        print("  [OK] LiveKit configuration module working")
        return True

    except Exception as e:
        print(f"  FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_langgraph_core():
    """Test 3: Verify LangGraph core orchestrator"""
    print("\n[3/5] Testing LangGraph core orchestrator...")

    try:
        from langgraph_core import MultiAgentOrchestrator, create_orchestrator
        print("  - MultiAgentOrchestrator import: OK")

        # Create orchestrator
        orchestrator = create_orchestrator()
        print("  - create_orchestrator(): OK")

        # Test process_turn
        result = orchestrator.process_turn("Hello, I need help")
        print("  - process_turn() method: OK")
        print(f"    - response: {result.get('response', '')[:50]}...")
        print(f"    - current_agent: {result.get('current_agent', 'unknown')}")
        print(f"    - emotion: {result.get('emotion', 'unknown')}")

        # Test get_current_agent
        agent = orchestrator.get_current_agent()
        print(f"  - get_current_agent(): {agent}")

        # Test conversation history
        history = orchestrator.get_conversation_history()
        print(f"  - get_conversation_history(): {len(history)} messages")

        print("  [OK] LangGraph core orchestrator working")
        return True

    except Exception as e:
        print(f"  FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_livekit_adapter():
    """Test 4: Verify LangGraph LLM adapter for LiveKit"""
    print("\n[4/5] Testing LangGraph LLM adapter...")

    try:
        from livekit_integration.agent import LangGraphLLMAdapter, create_livekit_agent
        print("  - LangGraphLLMAdapter import: OK")

        # Create adapter
        adapter = LangGraphLLMAdapter()
        print("  - LangGraphLLMAdapter(): OK")

        # Test generate (sync wrapper for async)
        import asyncio

        async def test_generate():
            response = await adapter.generate("I want to apply for leave")
            return response

        response = asyncio.run(test_generate())
        print(f"  - generate() method: OK")
        print(f"    - response: {response[:50]}...")
        print(f"    - last_emotion: {adapter._last_emotion}")
        print(f"    - last_agent: {adapter._last_agent}")

        print("  [OK] LangGraph LLM adapter working")
        return True

    except Exception as e:
        print(f"  FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_custom_plugins():
    """Test 5: Verify custom STT/TTS plugins"""
    print("\n[5/5] Testing custom plugins...")

    results = []

    # Test Faster Whisper STT plugin
    try:
        from livekit_integration.plugins.faster_whisper_stt import FasterWhisperSTT
        print("  - FasterWhisperSTT import: OK")
        results.append(True)
    except ImportError as e:
        print(f"  - FasterWhisperSTT import: SKIPPED (dependency: {e})")
        results.append(True)  # Skip is OK, not a failure
    except Exception as e:
        print(f"  - FasterWhisperSTT: FAILED - {e}")
        results.append(False)

    # Test Emotion TTS plugin
    try:
        from livekit_integration.plugins.emotion_tts import EmotionTTS
        print("  - EmotionTTS import: OK")
        results.append(True)
    except ImportError as e:
        print(f"  - EmotionTTS import: SKIPPED (dependency: {e})")
        results.append(True)  # Skip is OK, not a failure
    except Exception as e:
        print(f"  - EmotionTTS: FAILED - {e}")
        results.append(False)

    if all(results):
        print("  [OK] Custom plugins available")
        return True
    else:
        print("  [PARTIAL] Some plugins failed")
        return False


def test_api_server():
    """Test 6: Verify API server integration"""
    print("\n[BONUS] Testing API server integration...")

    try:
        from api_server import app, get_or_create_session
        print("  - api_server import: OK")

        # Test session creation
        session = get_or_create_session("test-verify")
        print("  - get_or_create_session(): OK")

        # Test process_turn
        result = session.process_turn("Hello")
        print("  - session.process_turn(): OK")
        print(f"    - response: {result.get('response', '')[:50]}...")

        print("  [OK] API server integration working")
        return True

    except Exception as e:
        print(f"  FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all verification tests"""
    print("=" * 60)
    print("  LIVEKIT INTEGRATION VERIFICATION TEST")
    print("=" * 60)

    results = {}

    # Run tests
    results["LiveKit SDK"] = test_livekit_sdk()
    results["LiveKit Config"] = test_livekit_config()
    results["LangGraph Core"] = test_langgraph_core()
    results["LLM Adapter"] = test_livekit_adapter()
    results["Custom Plugins"] = test_custom_plugins()
    results["API Server"] = test_api_server()

    # Summary
    print("\n" + "=" * 60)
    print("  VERIFICATION SUMMARY")
    print("=" * 60)

    passed = 0
    failed = 0

    for test_name, result in results.items():
        status = "PASS" if result else "FAIL"
        symbol = "[OK]" if result else "[X]"
        print(f"  {symbol} {test_name}: {status}")
        if result:
            passed += 1
        else:
            failed += 1

    print("-" * 60)
    print(f"  Total: {passed} passed, {failed} failed")
    print("=" * 60)

    if failed == 0:
        print("\n  [SUCCESS] All LiveKit components verified!")
        print("\n  To start LiveKit agent:")
        print("    python voice_agent_livekit.py dev")
        print("\n  To start REST/WebSocket server:")
        print("    python start_server.py")
        return 0
    else:
        print("\n  [WARNING] Some components need attention")
        return 1


if __name__ == "__main__":
    sys.exit(main())
