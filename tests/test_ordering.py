"""
Tests for the online ordering workflow.
Requires OPENAI_API_KEY to be set.
"""

from test_utils import (
    run_test_conversation,
    check_api_key,
    print_test_header,
    print_test_footer
)

WORKFLOW_PATH = "../workflows/online_ordering.yml"


def display_order_state(data):
    """Display order state."""
    print(f"State: customer={data.get('customer_name')}, email={data.get('email')}, "
          f"product={data.get('product')}, qty={data.get('quantity')}")


def test_happy_path():
    """Test successful order placement."""
    return run_test_conversation(
        WORKFLOW_PATH,
        "Happy Path (Laptop, Qty 2)",
        [
            "My name is Alice Johnson and my email is alice@example.com",
            "I'd like to order a laptop",
            "2 laptops please",
            "123 Main St, San Francisco, CA 94102"
        ],
        display_order_state
    )


def test_bulk_order_rejection():
    """Test rejection for bulk orders (qty > 10)."""
    print("\n💡 Testing bulk order rejection and loop back...")
    return run_test_conversation(
        WORKFLOW_PATH,
        "Bulk Order Path (Phone, Qty 15 → 5)",
        [
            "Bob Smith, bob@example.com",
            "I want to buy a phone",
            "15 phones",
            "5 phones",
            "456 Oak Ave, New York, NY 10001"
        ],
        display_order_state
    )


def test_headphones_path():
    """Test ordering headphones."""
    return run_test_conversation(
        WORKFLOW_PATH,
        "Headphones Path",
        [
            "Carol Davis, carol@test.com",
            "headphones please",
            "3",
            "789 Pine St, Seattle, WA 98101"
        ],
        display_order_state
    )


def main():
    """Run all online ordering tests."""
    if not check_api_key():
        return
    
    print_test_header("ONLINE ORDERING TESTS")
    
    try:
        for test_fn in [test_happy_path, test_bulk_order_rejection, test_headphones_path]:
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
