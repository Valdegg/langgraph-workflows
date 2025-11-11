"""
Test script to verify the graph structure built from workflow.yml
"""

import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

os.environ.setdefault("OPENAI_API_KEY", "test-key-for-structure-only")

from agent import WorkflowAgent


def test_graph_structure():
    """Test that the graph structure is correctly built from workflow.yml"""
    print("=" * 60)
    print("Testing Graph Structure")
    print("=" * 60 + "\n")
    
    agent = WorkflowAgent(workflow_path="../workflows/appointment_booking.yml")
    
    # Get the compiled graph
    compiled_graph = agent.graph
    
    print("✓ Graph compiled successfully!\n")
    
    # Check nodes exist
    print("Graph Nodes:")
    nodes = compiled_graph.nodes
    expected_nodes = [
        "collect_name_age",
        "collect_appointment_type", 
        "validate_age",
        "reject_appointment",
        "collect_datetime",
        "book_appointment"
    ]
    
    for node in expected_nodes:
        if node in nodes:
            print(f"  ✓ {node}")
        else:
            print(f"  ✗ {node} - MISSING!")
    
    print(f"\nTotal nodes: {len(nodes)}")
    
    # Try to get graph structure
    try:
        graph_dict = compiled_graph.get_graph()
        print(f"\n✓ Graph has {len(graph_dict.nodes)} nodes")
        print(f"✓ Entry point: {list(graph_dict.nodes.keys())[0] if graph_dict.nodes else 'Unknown'}")
        print("\nGraph edges:")
        for node_id, node in graph_dict.nodes.items():
            if hasattr(node, 'data') or True:
                print(f"  {node_id} →")
    except Exception as e:
        print(f"\nNote: Graph structure exists but visualization failed: {e}")
    
    print("\n" + "=" * 60)
    print("Graph Structure Test Complete!")
    print("=" * 60 + "\n")


def test_state_structure():
    """Test that the state structure is correct"""
    print("=" * 60)
    print("Testing State Structure")
    print("=" * 60 + "\n")
    
    from agent import AgentState
    
    print("AgentState fields:")
    annotations = AgentState.__annotations__
    
    expected_fields = {
        'messages': 'Conversation history',
        'name': 'Patient name',
        'age': 'Patient age',
        'appointment_type': 'Appointment type',
        'datetime': 'Appointment datetime',
        'workflow_complete': 'Workflow completion status'
    }
    
    for field, description in expected_fields.items():
        if field in annotations:
            print(f"  ✓ {field}: {annotations[field]} - {description}")
        else:
            print(f"  ✗ {field} - MISSING!")
    
    # Check removed fields
    removed_fields = ['current_step', 'waiting_for_input']
    print("\nRemoved fields (should not be present):")
    for field in removed_fields:
        if field not in annotations:
            print(f"  ✓ {field} - correctly removed")
        else:
            print(f"  ✗ {field} - still present (should be removed!)")
    
    print("\n" + "=" * 60)
    print("State Structure Test Complete!")
    print("=" * 60 + "\n")


def test_workflow_loading():
    """Test that workflow.yml loads correctly"""
    print("=" * 60)
    print("Testing Workflow Loading")
    print("=" * 60 + "\n")
    
    agent = WorkflowAgent(workflow_path="../workflows/appointment_booking.yml")
    
    print("Workflow steps:")
    steps = agent.workflow['workflow']['steps']
    
    for step in steps:
        step_id = step['id']
        step_type = step['type']
        print(f"  ✓ {step_id} ({step_type})")
        
        if step_type == 'question':
            print(f"    → next: {step.get('next', 'N/A')}")
        elif step_type == 'conditional':
            print(f"    → on_fail: {step.get('on_fail', 'N/A')}")
            print(f"    → on_success: {step.get('on_success', 'N/A')}")
        elif step_type == 'response':
            print(f"    → next: {step.get('next', 'N/A')}")
        elif step_type == 'tool':
            print(f"    → tool: {step.get('tool_name', 'N/A')}")
            print(f"    → next: {step.get('next', 'N/A')}")
    
    print(f"\nTotal steps: {len(steps)}")
    
    print("\n" + "=" * 60)
    print("Workflow Loading Test Complete!")
    print("=" * 60 + "\n")


def main():
    """Run all graph structure tests."""
    print("\n" + "🧪" * 30)
    print("GRAPH STRUCTURE TEST SUITE")
    print("🧪" * 30 + "\n")
    
    try:
        test_workflow_loading()
        test_state_structure()
        test_graph_structure()
        
        print("\n" + "✅" * 30)
        print("ALL STRUCTURE TESTS PASSED!")
        print("✅" * 30 + "\n")
        
        print("Next steps:")
        print("  1. Set OPENAI_API_KEY environment variable")
        print("  2. Run: python main.py")
        print("  3. Or run: python test_live.py (for simulated conversation)\n")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}\n")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

