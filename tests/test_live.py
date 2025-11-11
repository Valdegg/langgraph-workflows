"""
Tests for the appointment booking workflow.
Requires OPENAI_API_KEY to be set.
"""

from test_utils import (
    run_test_conversation,
    check_api_key,
    print_test_header,
    print_test_footer
)

WORKFLOW_PATH = "../workflows/appointment_booking.yml"


def display_appointment_state(data):
    """Display appointment booking state."""
    print(f"State: name={data.get('name')}, age={data.get('age')}, "
          f"type={data.get('appointment_type')}")


def test_happy_path():
    """Test successful adult appointment booking."""
    return run_test_conversation(
        WORKFLOW_PATH,
        "Happy Path (Adult, Age 25)",
        [
            "My name is John Doe and I am 25 years old",
            "adult's appointment please",
            "2025-12-15 10:00"
        ],
        display_appointment_state
    )


def test_rejection_path():
    """Test rejection for adult appointment with minor."""
    print("\n💡 Testing rejection and loop back...")
    return run_test_conversation(
        WORKFLOW_PATH,
        "Rejection Path (Adult, Age 15)",
        [
            "Tommy Smith, 15 years old",
            "I want an adult's appointment",
            "children's appointment then",
            "2025-12-20 14:00"
        ],
        display_appointment_state
    )


def test_childrens_path():
    """Test children's appointment (no validation needed)."""
    return run_test_conversation(
        WORKFLOW_PATH,
        "Children's Path (Age 8)",
        [
            "Emma Wilson, 8 years old",
            "children's appointment",
            "2025-11-30 15:30"
        ],
        display_appointment_state
    )


def main():
    """Run all appointment booking tests."""
    if not check_api_key():
        return
    
    print_test_header("APPOINTMENT BOOKING TESTS")
    
    try:
        for test_fn in [test_happy_path, test_rejection_path, test_childrens_path]:
            test_fn()
            print("\n" + "-" * 60)
        
        print_test_footer()
        
    except KeyboardInterrupt:
        print("\n\nTests interrupted.\n")
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}\n")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
