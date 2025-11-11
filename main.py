"""
Main entry point for the orchestrator agent system.
"""

import os
from dotenv import load_dotenv
from orchestrator import OrchestratorAgent, WORKFLOW_METADATA
from langchain_core.messages import AIMessage

# Load environment variables from .env file
load_dotenv()


def print_ai_messages(messages):
    """Print AI messages from the conversation."""
    for msg in messages:
        if isinstance(msg, AIMessage):
            print(f"\n🤖 Agent: {msg.content}\n")


def print_langgraph_state(orchestrator, state):
    """Visualize the actual LangGraph StateGraph from the compiled graph object."""
    current_workflow = state.get('current_workflow')
    
    if not current_workflow:
        print("\n💬 Free Chat Mode")
        print("\nOrchestrator StateGraph nodes:")
        
        # Get the actual graph structure from orchestrator
        try:
            graph_structure = orchestrator.graph.get_graph()
            for node_id in graph_structure.nodes.keys():
                marker = " ← [YOU ARE HERE]" if node_id == "chat" else ""
                print(f"  ● {node_id}{marker}")
        except Exception as e:
            print(f"  (Could not introspect graph: {e})")
        return
    
    # Get workflow agent and its ACTUAL compiled graph
    workflow_agent = orchestrator._get_workflow_agent(current_workflow)
    workflow_state = state.get('workflow_state', {})
    compiled_graph = workflow_agent.graph
    
    print(f"\n📊 LangGraph StateGraph")
    print("─" * 60)
    
    # Get the actual graph structure from LangGraph
    try:
        graph_structure = compiled_graph.get_graph()
        
        print(f"\nActual graph nodes from LangGraph:")
        
        # Get all nodes from the compiled graph
        all_nodes = list(graph_structure.nodes.keys())
        
        # Determine current step based on workflow state
        data = workflow_state.get('data', {})
        current_step = None
        
        # Simple heuristic: find first question node that doesn't have its data
        for node_id in all_nodes:
            if node_id.startswith('__'):
                continue
            # Try to find corresponding step in workflow config to check data
            try:
                step = workflow_agent._get_step(node_id)
                if step['type'] == 'question':
                    if not workflow_agent._has_required_data(workflow_state, step):
                        current_step = node_id
                        break
            except:
                pass
        
        # Print all nodes
        for node_id in all_nodes:
            is_current = node_id == current_step
            marker = " ← [YOU ARE HERE]" if is_current else ""
            
            # Check completion status
            is_complete = False
            if not node_id.startswith('__'):
                try:
                    step = workflow_agent._get_step(node_id)
                    if step['type'] == 'question':
                        is_complete = workflow_agent._has_required_data(workflow_state, step)
                except:
                    pass
            
            status = "✓" if is_complete else "○"
            if node_id.startswith('__'):
                status = "●"
            
            print(f"  {status} {node_id}{marker}")
        
        # Show edges
        print(f"\nGraph edges:")
        edge_count = 0
        for node_id, node_data in list(graph_structure.nodes.items())[:5]:  # Show first 5
            print(f"  {node_id} →")
            edge_count += 1
        if len(graph_structure.nodes) > 5:
            print(f"  ... ({len(graph_structure.nodes) - 5} more nodes)")
        
    except Exception as e:
        print(f"  (Could not introspect graph: {e})")
    
    # Show state
    print(f"\nWorkflow state:")
    data = workflow_state.get('data', {})
    if data:
        for key, value in data.items():
            print(f"  • {key} = {value}")
    else:
        print("  (no data collected yet)")
    
    print()


def print_state(state):
    """Print the current state for debugging."""
    # Orchestrator-level state
    current_workflow = state.get('current_workflow')
    if current_workflow:
        workflow_name = WORKFLOW_METADATA[current_workflow]["name"]
        print(f"\n💼 Workflow: {workflow_name}")
    else:
        print(f"\n💬 Free chat")
    
    # Workflow-specific state
    if current_workflow and state.get('workflow_state'):
        workflow_state = state['workflow_state']
        data = workflow_state.get('data', {})
        if data:
            print(f"📊 Collected: {', '.join([f'{k}={v}' for k, v in data.items()])}")
    
    print()


def main():
    """Run the orchestrator agent."""
    print("\n" + "🤖" * 30)
    print("INTELLIGENT WORKFLOW AGENT".center(60))
    print("🤖" * 30 + "\n")
    
    # Check for OpenAI API key
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  Error: OPENAI_API_KEY environment variable not set.")
        print("Please set your OpenAI API key:")
        print("export OPENAI_API_KEY='your-api-key-here'\n")
        return
    
    print("Welcome! I'm an AI assistant that can help you with:")
    print("  🏥 Booking medical appointments")
    print("  🛒 Ordering products online")
    print("  🛠️ Creating technical support tickets")
    print("\nI can also just chat with you! Tell me what you need.\n")
    
    # Initialize orchestrator
    try:
        orchestrator = OrchestratorAgent(model_name="gpt-4o")
        print("✅ Agent initialized successfully!\n")
    except Exception as e:
        print(f"❌ Error initializing agent: {e}")
        return
    
    # Start the conversation
    print("Commands: 'show graph' to see LangGraph state, 'quit' to exit\n")
    
    try:
        # Start with initial greeting
        state = orchestrator.run("Hello")
        print_ai_messages(state["messages"])
        print_state(state)
        
        # Conversation loop
        while True:
            user_input = input("👤 You: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ['quit', 'exit', 'bye', 'goodbye']:
                print("\n👋 Goodbye! Have a great day!\n")
                break
            
            # Special commands
            if user_input.lower() == 'show graph':
                print_langgraph_state(orchestrator, state)
                continue
            
            prev_count = len(state["messages"])
            state = orchestrator.continue_conversation(state, user_input)
            print_ai_messages(state["messages"][prev_count:])
            print_state(state)
            
            # If workflow just completed, offer to help more
            if state.get("workflow_complete") and state.get("current_workflow") is None:
                print("✅ Done! I can help with something else, or we can just chat.\n")
    
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye! Have a great day!\n")
    except Exception as e:
        print(f"\n❌ An error occurred: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
