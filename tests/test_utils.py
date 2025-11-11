"""
Shared utilities for workflow tests.
"""

import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from agent import WorkflowAgent
from langchain_core.messages import AIMessage

# Load environment variables
load_dotenv()


def print_ai_messages(messages):
    """Print AI messages from conversation."""
    for msg in (m for m in messages if isinstance(m, AIMessage)):
        print(f"\n🤖 Agent: {msg.content}\n")


def run_test_conversation(workflow_path, test_name, user_inputs, state_display_fn=None):
    """
    Run a test conversation with the given workflow.
    
    Args:
        workflow_path: Path to workflow YAML file
        test_name: Name of the test for display
        user_inputs: List of user input strings
        state_display_fn: Optional function to display state (takes data dict)
    
    Returns:
        Final state after conversation
    """
    print("\n" + "=" * 60)
    print(f"Test: {test_name}")
    print("=" * 60 + "\n")
    
    # Initialize agent and start conversation
    agent = WorkflowAgent(workflow_path=workflow_path)
    state = agent.run()
    print_ai_messages(state["messages"])
    
    # Process each user input
    for user_input in user_inputs:
        print(f">>> User: '{user_input}'")
        state = agent.continue_conversation(state, user_input)
        print_ai_messages(state["messages"][-2:])
        
        # Display state if function provided
        if state_display_fn:
            data = state.get('data', {})
            state_display_fn(data)
    
    # Display result
    status = "✅" if state.get("workflow_complete") else "⚠️"
    success = "completed successfully" if state.get("workflow_complete") else "not complete"
    print(f"\n{status} Workflow {success}!")
    
    return state


def check_api_key():
    """Check if OpenAI API key is set."""
    if not os.getenv("OPENAI_API_KEY"):
        print("\n⚠️  Error: OPENAI_API_KEY not set.")
        print("Please set it in your .env file or export it:\n")
        print("export OPENAI_API_KEY='your-api-key-here'\n")
        return False
    return True


def print_test_header(title):
    """Print a formatted test suite header."""
    print("\n" + "🧪" * 30)
    print(title.center(60))
    print("🧪" * 30)


def print_test_footer():
    """Print a formatted test suite footer."""
    print("\n" + "✅" * 30)
    print("ALL TESTS COMPLETED!".center(60))
    print("✅" * 30 + "\n")

