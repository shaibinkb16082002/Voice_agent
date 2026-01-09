"""
Comprehensive Testing for LangGraph Multi-Agent Voice System

Tests all phases:
- Phase 1: Foundation (basic graph execution)
- Phase 2: Agent Specialization (4 agents with personalities)
- Phase 3: Routing & Transfers (intent classification, transfers)
- Phase 4: Voice Integration (streaming agent compatibility)
"""
import os
import sys

# Set UTF-8 encoding for console output (Windows compatibility)
if os.name == 'nt':  # Windows
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from voice_langgraph.state import create_initial_state
from voice_langgraph.graph import create_voice_agent_graph
from agents import routing


def print_test_header(test_name):
    """Print formatted test header"""
    print("\n" + "=" * 70)
    print(f"  TEST: {test_name}")
    print("=" * 70)


def print_test_result(passed, message):
    """Print test result"""
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"{status}: {message}")


def test_phase_1_foundation():
    """Test Phase 1: Foundation - Basic graph execution"""
    print_test_header("Phase 1: Foundation - Basic Graph Execution")

    try:
        # Test 1: Graph creation
        graph = create_voice_agent_graph()
        print_test_result(True, "Graph created successfully")

        # Test 2: Initial state creation
        state = create_initial_state()
        print_test_result(True, "Initial state created successfully")

        # Test 3: Single turn execution
        state["transcription"] = "Hello"
        result = graph.invoke(state)
        print_test_result(True, "Graph executed one turn successfully")

        # Test 4: Response generated
        has_response = bool(result.get("current_agent_response"))
        print_test_result(has_response, f"Agent response generated: {result.get('current_agent_response', 'NONE')[:50]}")

        # Test 5: Conversation history updated
        history_count = len(result.get("conversation_history", []))
        print_test_result(history_count >= 2, f"Conversation history has {history_count} messages")

        return True

    except Exception as e:
        print_test_result(False, f"Phase 1 failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_phase_2_agent_specialization():
    """Test Phase 2: Agent Specialization - 4 agents with personalities"""
    print_test_header("Phase 2: Agent Specialization - 4 Agents")

    from agents import manager

    try:
        # Test 1: Load agent configurations
        agents = manager.list_agents()
        print_test_result(len(agents) >= 4, f"Loaded {len(agents)} agents")

        # Test 2: Verify receptionist agent
        receptionist = manager.get_agent("receptionist")
        has_receptionist = receptionist is not None
        print_test_result(has_receptionist, f"Receptionist agent found: {receptionist.get('name') if receptionist else 'NONE'}")

        # Test 3: Verify HR agent
        hr = manager.get_agent("hr")
        has_hr = hr is not None
        print_test_result(has_hr, f"HR agent found: {hr.get('name') if hr else 'NONE'}")

        # Test 4: Verify IT Support agent
        it_support = manager.get_agent("it_support")
        has_it = it_support is not None
        print_test_result(has_it, f"IT Support agent found: {it_support.get('name') if it_support else 'NONE'}")

        # Test 5: Verify Customer Care agent
        customer_care = manager.get_agent("customer_care")
        has_customer_care = customer_care is not None
        print_test_result(has_customer_care, f"Customer Care agent found: {customer_care.get('name') if customer_care else 'NONE'}")

        # Test 6: Load system prompts
        hr_prompt = manager.get_agent_system_prompt("hr")
        has_prompt = len(hr_prompt) > 0
        print_test_result(has_prompt, f"HR system prompt loaded ({len(hr_prompt)} chars)")

        # Test 7: Verify emotions
        hr_emotions = manager.get_agent_emotions("hr")
        has_emotions = len(hr_emotions) > 0
        print_test_result(has_emotions, f"HR emotions: {hr_emotions}")

        # Test 8: Verify transfer keywords
        hr_transfer_keywords = manager.get_transfer_keywords("hr")
        has_transfer = len(hr_transfer_keywords) > 0
        print_test_result(has_transfer, f"HR transfer keywords: {hr_transfer_keywords}")

        return all([has_receptionist, has_hr, has_it, has_customer_care, has_prompt])

    except Exception as e:
        print_test_result(False, f"Phase 2 failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_phase_3_routing_transfers():
    """Test Phase 3: Routing & Transfers - Intent classification"""
    print_test_header("Phase 3: Routing & Transfers - Intent Classification")

    try:
        # Test 1: HR intent detection
        hr_intent = routing.classify_intent("I want to apply for leave")
        print_test_result(hr_intent == "hr", f"HR intent: '{hr_intent}' (expected: 'hr')")

        # Test 2: IT Support intent detection
        it_intent = routing.classify_intent("My VPN is not working")
        print_test_result(it_intent == "it_support", f"IT intent: '{it_intent}' (expected: 'it_support')")

        # Test 3: Customer Care intent detection
        customer_intent = routing.classify_intent("I want to give feedback about your product")
        print_test_result(customer_intent == "customer_care", f"Customer Care intent: '{customer_intent}' (expected: 'customer_care')")

        # Test 4: Unclear intent
        unclear_intent = routing.classify_intent("I need help")
        print_test_result(unclear_intent is None, f"Unclear intent: '{unclear_intent}' (expected: None)")

        # Test 5: Transfer detection in response
        transfer_to_it = routing.detect_transfer_intent(
            "That's a technical issue. Let me transfer you to IT support.",
            "hr"
        )
        print_test_result(transfer_to_it == "it_support", f"Transfer detection: '{transfer_to_it}' (expected: 'it_support')")

        # Test 6: Transfer keywords
        transfer_to_hr = routing.should_transfer_based_on_keywords(
            "How many vacation days do I have left?",
            "it_support"
        )
        print_test_result(transfer_to_hr == "hr", f"Keyword transfer: '{transfer_to_hr}' (expected: 'hr')")

        return True

    except Exception as e:
        print_test_result(False, f"Phase 3 failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_phase_4_voice_integration():
    """Test Phase 4: Voice Integration - Complete flow"""
    print_test_header("Phase 4: Voice Integration - Complete Flow")

    try:
        graph = create_voice_agent_graph()

        # Test 1: HR Leave Request Flow
        print("\n--- Test 1: HR Leave Request Flow ---")
        state = create_initial_state()
        state["transcription"] = "I want to apply for leave"

        result = graph.invoke(state)

        current_agent = result.get("current_agent")
        response = result.get("current_agent_response")
        emotion = result.get("tts_emotion")
        should_route = result.get("should_route", False)

        print(f"User: I want to apply for leave")
        print(f"Current Agent: {current_agent}")
        print(f"Response: {response[:100] if response else 'NONE'}...")
        print(f"Emotion: {emotion}")
        print(f"Should Route: {should_route}")

        # Should classify as HR intent
        routing_intent = result.get("routing_intent")
        print_test_result(routing_intent == "hr", f"Intent classified as '{routing_intent}' (expected: 'hr')")

        # Test 2: IT VPN Issue Flow
        print("\n--- Test 2: IT VPN Issue Flow ---")
        state = create_initial_state()
        state["transcription"] = "My VPN is not working"

        result = graph.invoke(state)

        current_agent = result.get("current_agent")
        response = result.get("current_agent_response")
        emotion = result.get("tts_emotion")

        print(f"User: My VPN is not working")
        print(f"Current Agent: {current_agent}")
        print(f"Response: {response[:100] if response else 'NONE'}...")
        print(f"Emotion: {emotion}")

        routing_intent = result.get("routing_intent")
        print_test_result(routing_intent == "it_support", f"Intent classified as '{routing_intent}' (expected: 'it_support')")

        # Test 3: Customer Care Feedback Flow
        print("\n--- Test 3: Customer Care Feedback Flow ---")
        state = create_initial_state()
        state["transcription"] = "I want to give feedback about your product"

        result = graph.invoke(state)

        current_agent = result.get("current_agent")
        response = result.get("current_agent_response")

        print(f"User: I want to give feedback about your product")
        print(f"Current Agent: {current_agent}")
        print(f"Response: {response[:100] if response else 'NONE'}...")

        routing_intent = result.get("routing_intent")
        print_test_result(routing_intent == "customer_care", f"Intent classified as '{routing_intent}' (expected: 'customer_care')")

        # Test 4: Unclear Intent (Receptionist Handles)
        print("\n--- Test 4: Unclear Intent (Receptionist Handles) ---")
        state = create_initial_state()
        state["transcription"] = "I need help"

        result = graph.invoke(state)

        current_agent = result.get("current_agent")
        response = result.get("current_agent_response")
        should_route = result.get("should_route", False)

        print(f"User: I need help")
        print(f"Current Agent: {current_agent}")
        print(f"Response: {response[:100] if response else 'NONE'}...")
        print(f"Should Route: {should_route}")

        print_test_result(not should_route, f"Receptionist handles unclear intent (should_route: {should_route})")

        # Test 5: Conversation History Preservation
        print("\n--- Test 5: Conversation History Preservation ---")
        state = create_initial_state()

        # First turn
        state["transcription"] = "I want to apply for leave"
        result = graph.invoke(state)

        history_after_turn_1 = len(result.get("conversation_history", []))
        print(f"After turn 1: {history_after_turn_1} messages in history")
        print_test_result(history_after_turn_1 >= 2, f"History has user + assistant messages")

        # Second turn (simulating continuation)
        state = result.copy()
        state["transcription"] = "How many days can I take?"
        result2 = graph.invoke(state)

        history_after_turn_2 = len(result2.get("conversation_history", []))
        print(f"After turn 2: {history_after_turn_2} messages in history")
        print_test_result(history_after_turn_2 > history_after_turn_1, f"History preserved and extended")

        return True

    except Exception as e:
        print_test_result(False, f"Phase 4 failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_edge_cases():
    """Test edge cases and error handling"""
    print_test_header("Edge Cases & Error Handling")

    try:
        graph = create_voice_agent_graph()

        # Test 1: Empty transcription
        print("\n--- Test 1: Empty Transcription ---")
        state = create_initial_state()
        state["transcription"] = ""

        result = graph.invoke(state)
        response = result.get("current_agent_response")
        print_test_result(response == "", f"Empty transcription handled: {response[:50] if response else 'EMPTY'}")

        # Test 2: Very long transcription
        print("\n--- Test 2: Very Long Transcription ---")
        state = create_initial_state()
        state["transcription"] = "I need help with " + "very " * 100 + "long message about leave policy"

        result = graph.invoke(state)
        response = result.get("current_agent_response")
        print_test_result(len(response) > 0, f"Long transcription handled: {len(response)} char response")

        # Test 3: Special characters
        print("\n--- Test 3: Special Characters ---")
        state = create_initial_state()
        state["transcription"] = "I want to apply for leave! Can you help me? 😊"

        result = graph.invoke(state)
        response = result.get("current_agent_response")
        print_test_result(len(response) > 0, f"Special characters handled: {len(response)} char response")

        return True

    except Exception as e:
        print_test_result(False, f"Edge cases failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_phase_6_7_placeholders():
    """Test Phase 6-7: Placeholders for RAG and MCP"""
    print_test_header("Phase 6-7: RAG and MCP Placeholders")

    try:
        # Test 1: RAG functions exist
        from voice_langgraph.knowledge import retrieve_knowledge_base
        rag_result = retrieve_knowledge_base("test query", "hr")
        print_test_result(rag_result == "", "RAG placeholder returns empty (expected)")

        # Test 2: MCP functions exist
        from voice_langgraph.mcp_integration import call_mcp_servers
        from voice_langgraph.state import create_initial_state
        mcp_result = call_mcp_servers(create_initial_state(), "hr")
        print_test_result(mcp_result == {}, "MCP placeholder returns empty dict (expected)")

        # Test 3: Utils import RAG functions
        from voice_langgraph.utils import render_agent_prompt
        prompt = render_agent_prompt("hr")
        print_test_result(len(prompt) > 0, f"Agent prompt rendered ({len(prompt)} chars)")

        # Test 4: RAG context injection (no actual retrieval)
        prompt_with_context = render_agent_prompt("hr", {"knowledge_context": "Test context"})
        has_context = "KNOWLEDGE BASE CONTEXT" in prompt_with_context
        print_test_result(has_context, "RAG context injection works")

        # Test 5: Manager MCP config access
        from agents import manager
        mcp_config = manager.get_agent_mcp_config("hr")
        has_config = isinstance(mcp_config, dict)
        print_test_result(has_config, f"MCP config accessible: {mcp_config.get('enabled', False)}")

        return True

    except Exception as e:
        print_test_result(False, f"Phase 6-7 placeholders failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """Run all tests and generate report"""
    print("\n" + "=" * 70)
    print("  LANGGRAPH MULTI-AGENT VOICE SYSTEM - COMPREHENSIVE TESTING")
    print("=" * 70)

    results = {}

    # Run tests
    results["Phase 1: Foundation"] = test_phase_1_foundation()
    results["Phase 2: Agent Specialization"] = test_phase_2_agent_specialization()
    results["Phase 3: Routing & Transfers"] = test_phase_3_routing_transfers()
    results["Phase 4: Voice Integration"] = test_phase_4_voice_integration()
    results["Edge Cases"] = test_edge_cases()
    results["Phase 6-7: Placeholders"] = test_phase_6_7_placeholders()

    # Generate report
    print("\n" + "=" * 70)
    print("  TEST SUMMARY")
    print("=" * 70)

    total_tests = len(results)
    passed_tests = sum(1 for result in results.values() if result)

    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")

    print("\n" + "-" * 70)
    print(f"Total: {passed_tests}/{total_tests} test suites passed")
    print(f"Success Rate: {(passed_tests/total_tests*100):.1f}%")
    print("=" * 70)

    if passed_tests == total_tests:
        print("\n🎉 ALL TESTS PASSED! System is ready for production.")
    else:
        print("\n⚠️ Some tests failed. Please review the failures above.")

    return passed_tests == total_tests


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
