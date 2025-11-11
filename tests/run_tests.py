#!/usr/bin/env python3
"""
Master test runner for all workflows.
"""

import sys
from test_utils import check_api_key


def run_all_tests():
    """Run all workflow tests."""
    if not check_api_key():
        return False
    
    print("\n" + "=" * 60)
    print("RUNNING ALL WORKFLOW TESTS".center(60))
    print("=" * 60 + "\n")
    
    all_passed = True
    
    # Run appointment booking tests
    print("📋 Running Appointment Booking Tests...")
    try:
        from test_live import main as test_appointments
        test_appointments()
    except Exception as e:
        print(f"❌ Appointment tests failed: {e}")
        all_passed = False
    
    print("\n" + "=" * 60 + "\n")
    
    # Run online ordering tests
    print("🛒 Running Online Ordering Tests...")
    try:
        from test_ordering import main as test_ordering
        test_ordering()
    except Exception as e:
        print(f"❌ Ordering tests failed: {e}")
        all_passed = False
    
    print("\n" + "=" * 60 + "\n")
    
    # Run technical support tests
    print("🛠️  Running Technical Support Tests...")
    try:
        from test_support import main as test_support
        test_support()
    except Exception as e:
        print(f"❌ Support tests failed: {e}")
        all_passed = False
    
    print("\n" + "=" * 60 + "\n")
    
    # Run graph structure tests
    print("🔍 Running Graph Structure Tests...")
    try:
        from test_graph import main as test_graph
        test_graph()
    except Exception as e:
        print(f"❌ Graph tests failed: {e}")
        all_passed = False
    
    # Final summary
    print("\n" + "=" * 60)
    if all_passed:
        print("✅ ALL TEST SUITES PASSED!".center(60))
    else:
        print("❌ SOME TESTS FAILED".center(60))
    print("=" * 60 + "\n")
    
    return all_passed


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

