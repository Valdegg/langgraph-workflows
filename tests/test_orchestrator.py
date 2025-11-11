"""
Test the orchestrator agent with various conversation flows.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from dotenv import load_dotenv
load_dotenv()  # Load .env file for API keys

from orchestrator import OrchestratorAgent
from langchain_core.messages import HumanMessage, AIMessage


def print_state(state, title="STATE"):
    """Print state for debugging."""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")
    print(f"Mode: {'WORKFLOW' if state.get('current_workflow') else 'FREE CHAT'}")
    if state.get('current_workflow'):
        print(f"Workflow: {state['current_workflow']}")
    print(f"Workflow Complete: {state.get('workflow_complete', False)}")
    print(f"Messages: {len(state.get('messages', []))}")
    
    # Print last message
    messages = state.get('messages', [])
    if messages:
        last_msg = messages[-1]
        if isinstance(last_msg, AIMessage):
            print(f"Agent: {last_msg.content[:100]}...")
    print(f"{'='*60}\n")


def test_free_chat():
    """Test 1: Free chat without entering any workflow."""
    print("\n🧪 TEST 1: Free Chat Mode")
    print("-" * 60)
    
    orchestrator = OrchestratorAgent()
    
    # Start conversation
    state = orchestrator.run("Hi there!")
    print_state(state, "After greeting")
    assert state.get('current_workflow') is None, "Should stay in free chat"
    
    # Continue chatting
    state = orchestrator.continue_conversation(state, "What's the weather like?")
    print_state(state, "After weather question")
    assert state.get('current_workflow') is None, "Should still be in free chat"
    
    print("✅ TEST 1 PASSED: Free chat works correctly\n")


def test_appointment_booking_entry():
    """Test 2: Entering appointment booking workflow."""
    print("\n🧪 TEST 2: Appointment Booking Workflow Entry")
    print("-" * 60)
    
    orchestrator = OrchestratorAgent()
    
    # Trigger appointment booking
    state = orchestrator.run("I need to book a doctor's appointment")
    print_state(state, "After appointment request")
    
    # Should enter appointment_booking workflow
    assert state.get('current_workflow') == 'appointment_booking', \
        f"Should enter appointment_booking workflow, got: {state.get('current_workflow')}"
    
    print("✅ TEST 2 PASSED: Successfully entered appointment booking workflow\n")


def test_ordering_entry():
    """Test 3: Entering online ordering workflow."""
    print("\n🧪 TEST 3: Online Ordering Workflow Entry")
    print("-" * 60)
    
    orchestrator = OrchestratorAgent()
    
    # Trigger ordering
    state = orchestrator.run("I want to buy a laptop")
    print_state(state, "After order request")
    
    # Should enter online_ordering workflow
    assert state.get('current_workflow') == 'online_ordering', \
        f"Should enter online_ordering workflow, got: {state.get('current_workflow')}"
    
    print("✅ TEST 3 PASSED: Successfully entered online ordering workflow\n")


def test_support_entry():
    """Test 4: Entering tech support workflow."""
    print("\n🧪 TEST 4: Tech Support Workflow Entry")
    print("-" * 60)
    
    orchestrator = OrchestratorAgent()
    
    # Trigger support
    state = orchestrator.run("My laptop is not working properly")
    print_state(state, "After support request")
    
    # Should enter tech_support workflow
    assert state.get('current_workflow') == 'tech_support', \
        f"Should enter tech_support workflow, got: {state.get('current_workflow')}"
    
    print("✅ TEST 4 PASSED: Successfully entered tech support workflow\n")


def test_workflow_continuation():
    """Test 5: Continuing a workflow after entry."""
    print("\n🧪 TEST 5: Workflow Continuation")
    print("-" * 60)
    
    orchestrator = OrchestratorAgent()
    
    # Enter appointment booking
    state = orchestrator.run("I'd like to book an appointment")
    print_state(state, "Initial entry")
    assert state.get('current_workflow') == 'appointment_booking'
    
    # Continue with data
    state = orchestrator.continue_conversation(state, "My name is John and I'm 25")
    print_state(state, "After providing name/age")
    assert state.get('current_workflow') == 'appointment_booking', "Should stay in workflow"
    
    # Check if data was collected
    if state.get('workflow_state'):
        data = state['workflow_state'].get('data', {})
        print(f"Collected data: {data}")
    
    print("✅ TEST 5 PASSED: Workflow continuation works\n")


def run_all_tests():
    """Run all orchestrator tests."""
    print("\n" + "🧪" * 30)
    print("ORCHESTRATOR AGENT TESTS".center(60))
    print("🧪" * 30)
    
    tests = [
        test_free_chat,
        test_appointment_booking_entry,
        test_ordering_entry,
        test_support_entry,
        test_workflow_continuation
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"❌ TEST FAILED: {test.__name__}")
            print(f"   Error: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("=" * 60 + "\n")
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

