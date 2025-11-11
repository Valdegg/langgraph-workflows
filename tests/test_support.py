"""
Tests for the technical support workflow.
Requires OPENAI_API_KEY to be set.
"""

from test_utils import (
    run_test_conversation,
    check_api_key,
    print_test_header,
    print_test_footer
)

WORKFLOW_PATH = "../workflows/tech_support.yml"


def display_support_state(data):
    """Display support ticket state."""
    print(f"State: customer={data.get('customer_name')}, device={data.get('device_type')}, "
          f"urgency={data.get('urgency_level')}, troubleshooting={data.get('basic_troubleshooting_done')}")


def test_happy_path_medium_priority():
    """Test successful medium priority ticket creation."""
    return run_test_conversation(
        WORKFLOW_PATH,
        "Happy Path (Medium Priority, Desktop)",
        [
            "John Smith, john@example.com",
            "desktop computer",
            "My computer keeps freezing when I open multiple applications",
            "yes",
            "medium priority please"
        ],
        display_support_state
    )


def test_no_troubleshooting_loop():
    """Test loop back when user hasn't done basic troubleshooting."""
    print("\n💡 Testing troubleshooting loop...")
    return run_test_conversation(
        WORKFLOW_PATH,
        "No Troubleshooting Done → Loop Back",
        [
            "Sarah Johnson, sarah@tech.com",
            "laptop",
            "WiFi keeps disconnecting every few minutes",
            "no",
            "yes, just did it",
            "medium"
        ],
        display_support_state
    )


def test_high_priority_with_premium():
    """Test high priority ticket with premium support."""
    return run_test_conversation(
        WORKFLOW_PATH,
        "High Priority with Premium Support",
        [
            "Mike Chen, mike@company.com",
            "mobile phone",
            "Cannot access critical business app, getting authentication errors",
            "yes",
            "high - this is blocking my work",
            "yes"
        ],
        display_support_state
    )


def test_high_priority_without_premium():
    """Test high priority attempt without premium support (should downgrade)."""
    print("\n💡 Testing premium support requirement...")
    return run_test_conversation(
        WORKFLOW_PATH,
        "High Priority without Premium → Downgrade",
        [
            "Lisa Brown, lisa@email.com",
            "tablet",
            "Screen is flickering and apps crash frequently",
            "yes",
            "high urgency",
            "no",
            "medium then"
        ],
        display_support_state
    )


def test_low_priority_tablet():
    """Test low priority ticket for tablet."""
    return run_test_conversation(
        WORKFLOW_PATH,
        "Low Priority (Tablet)",
        [
            "Alex Rivera, alex@test.com",
            "tablet device",
            "Battery drains faster than usual",
            "yes",
            "low - not urgent"
        ],
        display_support_state
    )


def main():
    """Run all technical support tests."""
    if not check_api_key():
        return
    
    print_test_header("TECHNICAL SUPPORT TESTS")
    
    try:
        test_functions = [
            test_happy_path_medium_priority,
            test_no_troubleshooting_loop,
            test_high_priority_with_premium,
            test_high_priority_without_premium,
            test_low_priority_tablet
        ]
        
        for test_fn in test_functions:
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

