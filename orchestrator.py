"""
Orchestrator agent that manages free chat and workflow routing.
The orchestrator decides when to enter a workflow (like calling a tool).
"""

import json
from typing import TypedDict, Annotated, Sequence, Literal
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from agent import WorkflowAgent


class OrchestratorState(TypedDict):
    """State for the orchestrator agent."""
    messages: Annotated[Sequence[BaseMessage], "The messages in the conversation"]
    current_workflow: str | None  # None means free chat, otherwise workflow name
    workflow_state: dict | None  # State of the active workflow
    workflow_complete: bool


# Workflow metadata - describes what each workflow does
WORKFLOW_METADATA = {
    "appointment_booking": {
        "name": "Appointment Booking",
        "description": "Book medical appointments (children's or adult's). Requires: name, age, appointment type, date/time.",
        "path": "workflows/appointment_booking.yml",
        "keywords": ["appointment", "book", "schedule", "doctor", "medical", "checkup", "visit"]
    },
    "online_ordering": {
        "name": "Online Ordering",
        "description": "Order products online (laptop, phone, tablet, headphones). Requires: name, email, product, quantity, shipping address.",
        "path": "workflows/online_ordering.yml",
        "keywords": ["order", "buy", "purchase", "shop", "product", "laptop", "phone", "tablet", "headphones"]
    },
    "tech_support": {
        "name": "Technical Support",
        "description": "Create IT support tickets for device issues. Requires: name, email, device type, issue description, urgency.",
        "path": "workflows/tech_support.yml",
        "keywords": ["support", "help", "issue", "problem", "broken", "not working", "error", "ticket", "fix"]
    }
}


class OrchestratorAgent:
    """
    Orchestrator agent that manages:
    1. Free chat mode (no workflow active)
    2. Workflow selection (deciding which workflow to enter)
    3. Workflow execution (delegating to WorkflowAgent)
    """
    
    def __init__(self, model_name: str = "gpt-4o"):
        self.model = ChatOpenAI(model=model_name, temperature=0.7)
        self.workflow_agents = {}  # Cache workflow agents
        self.graph = self._build_graph()
    
    def _get_workflow_agent(self, workflow_key: str) -> WorkflowAgent:
        """Get or create a workflow agent."""
        if workflow_key not in self.workflow_agents:
            workflow_path = WORKFLOW_METADATA[workflow_key]["path"]
            self.workflow_agents[workflow_key] = WorkflowAgent(workflow_path)
        return self.workflow_agents[workflow_key]
    
    def _chat_node(self, state: OrchestratorState) -> OrchestratorState:
        """
        Free chat node - responds to user naturally without entering a workflow.
        """
        messages = list(state["messages"])
        
        # Build system prompt
        system_prompt = """You are a helpful AI assistant with access to structured workflows to help users achieve their goals.

YOUR ROLE: Like an AI agent with tool-calling, you can activate workflows (like tools) when they help the user accomplish something.

Available workflows:
1. **Appointment Booking** - Schedule medical appointments
2. **Online Ordering** - Order products (laptop, phone, tablet, headphones)
3. **Technical Support** - Create IT support tickets for device issues

When a user's goal matches one of these workflows, you'll be able to activate it and guide them through the necessary steps to complete their task.

For now, chat naturally and help the user. Be friendly, brief, and helpful."""

        # Get conversational response
        llm_messages = [SystemMessage(content=system_prompt)] + messages
        response = self.model.invoke(llm_messages)
        
        messages.append(AIMessage(content=response.content))
        return {**state, "messages": messages}
    
    def _workflow_router(self, state: OrchestratorState) -> str:
        """
        Decide whether to:
        - Stay in chat mode
        - Enter a workflow
        - Continue executing active workflow
        """
        # If already in a workflow, continue it
        if state.get("current_workflow"):
            return "execute_workflow"
        
        # Check if we should enter a workflow
        messages = state["messages"]
        if not messages or not isinstance(messages[-1], HumanMessage):
            return "chat"
        
        user_message = messages[-1].content.lower()
        
        # Use LLM to determine if user wants to enter a workflow
        system_prompt = f"""You are an AI assistant routing user requests to appropriate workflows (like selecting which tool to call).

YOUR GOAL: Determine if the user's request can be helped by activating one of the available workflows.

Available workflows (tools):
{json.dumps({k: {"name": v["name"], "description": v["description"]} for k, v in WORKFLOW_METADATA.items()}, indent=2)}

User message: "{user_message}"

Analyze if their goal matches one of these workflows. Use your understanding of intent:
- "I need to see a doctor" → appointment_booking
- "Want to buy a laptop" → online_ordering  
- "My computer is broken" → tech_support
- "What's the weather?" → null (no workflow needed)

Respond with ONLY a JSON object:
{{"workflow": "appointment_booking" | "online_ordering" | "tech_support" | null, "confidence": 0.0-1.0, "reason": "brief explanation"}}

If confidence < 0.7, set workflow to null (stay in chat mode).
"""
        
        try:
            response = self.model.invoke([SystemMessage(content=system_prompt)])
            decision = json.loads(response.content.strip())
            
            if decision.get("workflow") and decision.get("confidence", 0) >= 0.7:
                return decision["workflow"]
            else:
                return "chat"
        except:
            # Fallback to chat if routing fails
            return "chat"
    
    def _enter_workflow_node(self, state: OrchestratorState, workflow_key: str) -> OrchestratorState:
        """
        Enter a workflow - let the workflow handle the conversation.
        """
        messages = list(state["messages"])
        workflow_name = WORKFLOW_METADATA[workflow_key]["name"]
        
        # Initialize workflow agent
        workflow_agent = self._get_workflow_agent(workflow_key)
        
        # IMPORTANT: Pass the FULL conversation history to the workflow so it can reference
        # what was said before (e.g., "I need a laptop" from free chat mode)
        # Create initial workflow state with FULL conversation history
        workflow_initial_state = {
            "messages": state["messages"],  # Pass full history!
            "data": {},
            "workflow_complete": False
        }
        
        # Run workflow starting from this state
        workflow_state = workflow_agent.graph.invoke(workflow_initial_state)
        
        # Add workflow's NEW responses to messages (skip the history we already have)
        prev_msg_count = len(state["messages"])
        workflow_messages = workflow_state.get("messages", [])
        new_messages = workflow_messages[prev_msg_count:]
        
        # Add only AI messages from the workflow
        for msg in new_messages:
            if isinstance(msg, AIMessage):
                messages.append(msg)
        
        return {
            **state,
            "messages": messages,
            "current_workflow": workflow_key,
            "workflow_state": workflow_state,
            "workflow_complete": workflow_state.get("workflow_complete", False)
        }
    
    def _execute_workflow_node(self, state: OrchestratorState) -> OrchestratorState:
        """
        Continue executing the active workflow.
        """
        workflow_key = state["current_workflow"]
        workflow_agent = self._get_workflow_agent(workflow_key)
        workflow_state = state["workflow_state"]
        
        # Get the last user message
        messages = state["messages"]
        user_messages = [m for m in messages if isinstance(m, HumanMessage)]
        if not user_messages:
            return state
        
        last_user_msg = user_messages[-1].content
        
        # Continue workflow
        prev_msg_count = len(workflow_state.get("messages", []))
        workflow_state = workflow_agent.continue_conversation(workflow_state, last_user_msg)
        
        # Add new workflow messages to orchestrator messages
        new_workflow_messages = workflow_state.get("messages", [])[prev_msg_count:]
        updated_messages = list(messages) + [m for m in new_workflow_messages if isinstance(m, AIMessage)]
        
        # Check if workflow is complete
        workflow_complete = workflow_state.get("workflow_complete", False)
        
        if workflow_complete:
            # Exit workflow, return to chat mode
            return {
                **state,
                "messages": updated_messages,
                "current_workflow": None,
                "workflow_state": None,
                "workflow_complete": True
            }
        else:
            return {
                **state,
                "messages": updated_messages,
                "workflow_state": workflow_state,
                "workflow_complete": False
            }
    
    def _create_workflow_nodes(self):
        """Create entry nodes for each workflow."""
        nodes = {}
        for workflow_key in WORKFLOW_METADATA.keys():
            def make_node(wf_key):
                return lambda state: self._enter_workflow_node(state, wf_key)
            nodes[workflow_key] = make_node(workflow_key)
        return nodes
    
    def _build_graph(self) -> StateGraph:
        """Build the orchestrator graph."""
        graph = StateGraph(OrchestratorState)
        
        # Add nodes
        graph.add_node("chat", self._chat_node)
        graph.add_node("execute_workflow", self._execute_workflow_node)
        
        # Add workflow entry nodes
        workflow_nodes = self._create_workflow_nodes()
        for workflow_key, node_fn in workflow_nodes.items():
            graph.add_node(workflow_key, node_fn)
        
        # Set entry point
        graph.set_entry_point("router")
        graph.add_node("router", lambda s: s)
        
        # Router edges
        route_map = {
            "chat": "chat",
            "execute_workflow": "execute_workflow",
            **{wf_key: wf_key for wf_key in WORKFLOW_METADATA.keys()}
        }
        graph.add_conditional_edges("router", self._workflow_router, route_map)
        
        # All nodes end after execution (return to user for next input)
        graph.add_edge("chat", END)
        graph.add_edge("execute_workflow", END)
        for workflow_key in WORKFLOW_METADATA.keys():
            graph.add_edge(workflow_key, END)
        
        return graph.compile()
    
    def run(self, user_input: str = None) -> OrchestratorState:
        """Start the orchestrator."""
        initial_state = {
            "messages": [HumanMessage(content=user_input)] if user_input else [],
            "current_workflow": None,
            "workflow_state": None,
            "workflow_complete": False
        }
        return self.graph.invoke(initial_state)
    
    def continue_conversation(self, state: OrchestratorState, user_input: str) -> OrchestratorState:
        """Continue the conversation."""
        updated_state = {
            **state,
            "messages": list(state["messages"]) + [HumanMessage(content=user_input)]
        }
        return self.graph.invoke(updated_state)

