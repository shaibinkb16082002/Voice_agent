"""Test LangGraph Multi-Agent System - Phase 1

Simple test script to verify basic LangGraph flow:
audio_input -> receptionist -> tts -> continue -> [loop or end]
"""
import sys
import os

# Set UTF-8 encoding for console output
if os.name == 'nt':  # Windows
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from voice_langgraph.state import create_initial_state
from voice_langgraph.graph import create_voice_agent_graph
from voice_langgraph.utils import debug_state


def test_basic_flow():
    """Test basic conversation flow"""

    print("\n" + "=" * 70)
    print("  TESTING LANGGRAPH MULTI-AGENT SYSTEM - PHASE 1")
    print("=" * 70 + "\n")

    # Create graph
    print("Building LangGraph state machine...")
    try:
        graph = create_voice_agent_graph()
        print("OK Graph created successfully\n")
    except Exception as e:
        print(f"ERROR creating graph: {e}")
        return False

    # Create initial state
    print("Initializing state...")
    state = create_initial_state()
    print("OK State initialized\n")

    # Test conversation
    test_messages = [
        "Hello!",
        "How are you today?",
        "Tell me about yourself",
        "goodbye"
    ]

    for i, user_message in enumerate(test_messages, 1):
        print(f"\n{'-' * 70}")
        print(f"Turn {i}/{len(test_messages)}")
        print(f"{'-' * 70}")

        # Set transcription (simulate STT)
        state["transcription"] = user_message

        print(f"\nUser: {user_message}")

        try:
            # Execute graph
            print("Processing through LangGraph...")

            # Invoke graph with current state
            result_state = graph.invoke(state)

            # Update state for next turn
            state = result_state

            # Display agent response
            agent_response = state.get("current_agent_response", "")
            current_agent = state.get("current_agent", "")
            emotion = state.get("tts_emotion", "")

            print(f"\nAgent ({current_agent}): {agent_response}")
            print(f"Emotion: {emotion}")

            # Check if session ended
            if not state.get("session_active", True):
                print("\nOK Session ended gracefully")
                break

        except Exception as e:
            print(f"\nERROR processing turn {i}: {e}")
            import traceback
            traceback.print_exc()
            return False

    print("\n" + "=" * 70)
    print("  OK TEST COMPLETED SUCCESSFULLY")
    print("=" * 70)

    # Display final state
    print("\nFinal State:")
    print(debug_state(state))

    return True


def test_state_accumulation():
    """Test that conversation history accumulates correctly"""

    print("\n" + "=" * 70)
    print("  TESTING STATE ACCUMULATION")
    print("=" * 70 + "\n")

    graph = create_voice_agent_graph()
    state = create_initial_state()

    # Two turns
    messages = ["Hello!", "How are you?"]

    for msg in messages:
        state["transcription"] = msg
        result_state = graph.invoke(state)
        state = result_state

    # Check history length
    history = state.get("conversation_history", [])
    expected_length = len(messages) * 2  # user + assistant per turn

    print(f"Conversation history length: {len(history)}")
    print(f"Expected length: {expected_length}")

    if len(history) == expected_length:
        print("OK State accumulation working correctly")
        return True
    else:
        print("ERROR State accumulation failed")
        return False


if __name__ == "__main__":
    print("\nStarting LangGraph Tests...\n")

    # Test 1: Basic flow
    test1_passed = test_basic_flow()

    # Test 2: State accumulation
    test2_passed = test_state_accumulation()

    # Summary
    print("\n" + "=" * 70)
    print("  TEST SUMMARY")
    print("=" * 70)
    print(f"  Basic Flow Test: {'PASS' if test1_passed else 'FAIL'}")
    print(f"  State Accumulation Test: {'PASS' if test2_passed else 'FAIL'}")
    print("=" * 70 + "\n")

    # Exit code
    sys.exit(0 if (test1_passed and test2_passed) else 1)
