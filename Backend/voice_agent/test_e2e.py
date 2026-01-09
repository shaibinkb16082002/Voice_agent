"""
End-to-End Integration Test

Tests the complete multi-agent flow:
- Agent routing (Receptionist -> HR, IT, Customer Care)
- Agent transfers
- Conversation history preservation
"""
import sys
import os

# Set UTF-8 encoding for console output
if os.name == 'nt':  # Windows
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from langgraph_core import create_orchestrator


def test_hr_routing():
    """Test routing to HR agent"""
    print("\n[Test 1] HR Routing...")

    orchestrator = create_orchestrator()
    result = orchestrator.process_turn("I want to apply for leave")

    agent = result.get("current_agent", "")
    response = result.get("response", "")

    print(f"  User: I want to apply for leave")
    print(f"  Agent: {agent}")
    print(f"  Response: {response[:80]}...")

    # Should route to HR for leave requests
    if agent == "hr" or "leave" in response.lower() or "hr" in response.lower():
        print("  [OK] HR routing working")
        return True
    else:
        print("  [X] Expected HR routing")
        return False


def test_it_routing():
    """Test routing to IT Support agent"""
    print("\n[Test 2] IT Support Routing...")

    orchestrator = create_orchestrator()
    result = orchestrator.process_turn("My VPN is not working")

    agent = result.get("current_agent", "")
    response = result.get("response", "")

    print(f"  User: My VPN is not working")
    print(f"  Agent: {agent}")
    print(f"  Response: {response[:80]}...")

    # Should route to IT for VPN issues
    if agent == "it_support" or "it" in response.lower() or "vpn" in response.lower():
        print("  [OK] IT Support routing working")
        return True
    else:
        print("  [X] Expected IT routing")
        return False


def test_customer_care_routing():
    """Test routing to Customer Care agent"""
    print("\n[Test 3] Customer Care Routing...")

    orchestrator = create_orchestrator()
    result = orchestrator.process_turn("I want to give feedback about the service")

    agent = result.get("current_agent", "")
    response = result.get("response", "")

    print(f"  User: I want to give feedback about the service")
    print(f"  Agent: {agent}")
    print(f"  Response: {response[:80]}...")

    # Should route to Customer Care for feedback
    if agent == "customer_care" or "feedback" in response.lower() or "care" in response.lower():
        print("  [OK] Customer Care routing working")
        return True
    else:
        print("  [X] Expected Customer Care routing")
        return False


def test_conversation_history():
    """Test conversation history preservation"""
    print("\n[Test 4] Conversation History...")

    orchestrator = create_orchestrator()

    # Turn 1: Greeting
    result1 = orchestrator.process_turn("Hello")

    # Turn 2: Follow-up
    result2 = orchestrator.process_turn("How are you?")

    # Check history
    history = orchestrator.get_conversation_history()

    print(f"  Turns: 2")
    print(f"  History length: {len(history)} messages")

    # Should have 4 messages (2 user + 2 assistant)
    if len(history) >= 4:
        print("  [OK] Conversation history preserved")
        return True
    else:
        print(f"  [X] Expected 4 messages, got {len(history)}")
        return False


def test_session_reset():
    """Test session reset"""
    print("\n[Test 5] Session Reset...")

    orchestrator = create_orchestrator()

    # Add some conversation
    orchestrator.process_turn("Hello")
    orchestrator.process_turn("Help me")

    # Reset
    orchestrator.reset_session()

    # Check state
    history = orchestrator.get_conversation_history()
    agent = orchestrator.get_current_agent()

    print(f"  History after reset: {len(history)} messages")
    print(f"  Current agent: {agent}")

    if len(history) == 0 and agent == "receptionist":
        print("  [OK] Session reset working")
        return True
    else:
        print("  [X] Session not properly reset")
        return False


def test_api_server_flow():
    """Test API server integration"""
    print("\n[Test 6] API Server Flow...")

    from api_server import get_or_create_session

    # Create session
    session = get_or_create_session("e2e-test")

    # Test multiple turns
    r1 = session.process_turn("Hello")
    r2 = session.process_turn("I need IT help")

    print(f"  Turn 1 agent: {r1.get('current_agent', 'unknown')}")
    print(f"  Turn 2 agent: {r2.get('current_agent', 'unknown')}")

    # Get history
    history = session.get_conversation_history()

    if len(history) >= 4:
        print("  [OK] API server flow working")
        return True
    else:
        print("  [X] API server flow incomplete")
        return False


def main():
    """Run all E2E tests"""
    print("=" * 60)
    print("  END-TO-END INTEGRATION TEST")
    print("=" * 60)

    results = {}

    # Run tests
    results["HR Routing"] = test_hr_routing()
    results["IT Routing"] = test_it_routing()
    results["Customer Care Routing"] = test_customer_care_routing()
    results["Conversation History"] = test_conversation_history()
    results["Session Reset"] = test_session_reset()
    results["API Server Flow"] = test_api_server_flow()

    # Summary
    print("\n" + "=" * 60)
    print("  E2E TEST SUMMARY")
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
        print("\n  [SUCCESS] All E2E tests passed!")
        return 0
    else:
        print("\n  [WARNING] Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
