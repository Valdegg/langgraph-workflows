"""
LangGraph Studio entry points.
Exposes compiled graphs for use with `langgraph dev`.
"""

from orchestrator import OrchestratorAgent
from agent import WorkflowAgent

# Main orchestrator graph - routes between chat and workflows
# Lazy initialization ensures API key is loaded from .env before creating the graph
_orchestrator = None
def _get_orchestrator():
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = OrchestratorAgent()
    return _orchestrator

graph = property(lambda self: _get_orchestrator().graph)

# For direct access (LangGraph Studio will call this)
def get_graph():
    return _get_orchestrator().graph

# Expose as module-level attribute for langgraph dev
graph = get_graph()

# Individual workflow graphs (for testing/debugging)
_appointment_agent = None
def get_appointment_graph():
    global _appointment_agent
    if _appointment_agent is None:
        _appointment_agent = WorkflowAgent("workflows/appointment_booking.yml")
    return _appointment_agent.graph

appointment_graph = get_appointment_graph()

_ordering_agent = None
def get_ordering_graph():
    global _ordering_agent
    if _ordering_agent is None:
        _ordering_agent = WorkflowAgent("workflows/online_ordering.yml")
    return _ordering_agent.graph

ordering_graph = get_ordering_graph()

_support_agent = None
def get_support_graph():
    global _support_agent
    if _support_agent is None:
        _support_agent = WorkflowAgent("workflows/tech_support.yml")
    return _support_agent.graph

support_graph = get_support_graph()

