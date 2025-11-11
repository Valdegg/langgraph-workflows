"""
Generic workflow agent - completely workflow-agnostic.
All workflow-specific logic is defined in workflow.yml.
"""

import json
import yaml
from typing import TypedDict, Annotated, Sequence, Callable, Any
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from tools import TOOL_MAP


class AgentState(TypedDict):
    """Generic state for any workflow."""
    messages: Annotated[Sequence[BaseMessage], "The messages in the conversation"]
    data: dict  # All collected data goes here
    workflow_complete: bool


class WorkflowAgent:
    """Generic agent that executes any workflow defined in YAML."""
    
    def __init__(self, workflow_path: str, model_name: str = "gpt-4o"):
        self.workflow = self._load_workflow(workflow_path)
        self.model = ChatOpenAI(model=model_name, temperature=0)
        self.state_fields = self.workflow['workflow'].get('state_fields', [])
        self.graph = self._build_graph()
        
    def _load_workflow(self, workflow_path: str) -> dict:
        with open(workflow_path, 'r') as f:
            return yaml.safe_load(f)
    
    def _get_step(self, step_id: str) -> dict:
        for step in self.workflow['workflow']['steps']:
            if step['id'] == step_id:
                return step
        raise ValueError(f"Step {step_id} not found")
    
    def _has_required_data(self, state: AgentState, step: dict) -> bool:
        """Check if state has all required data for a step."""
        if step['type'] != 'question' or 'extract' not in step:
            return False
        
        extract = step['extract']
        data = state.get('data', {})
        fields = extract.get('fields', [])
        
        return all(data.get(f['name']) is not None for f in fields)
    
    def _extract_json(self, content: str) -> dict:
        """Extract JSON from LLM response, handling markdown code blocks."""
        content = content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        return json.loads(content.strip())
    
    def _extract_data(self, state: AgentState, step: dict, user_message: str) -> AgentState:
        """Use LLM to extract required data fields from user message."""
        extract = step.get('extract', {})
        if not extract or 'fields' not in extract:
            return state
        
        data = dict(state.get('data', {}))
        fields = extract['fields']
        messages = state.get('messages', [])
        
        # Build context about what we need and what we have
        field_descriptions = []
        for f in fields:
            desc = f"{f['name']} ({f.get('type', 'string')})"
            if 'valid_values' in f:
                desc += f" [must be one of: {', '.join(f['valid_values'])}]"
            field_descriptions.append(desc)
        
        context_items = [f"{k}: {v}" for k, v in data.items() if v is not None]
        context = f"Already collected: {', '.join(context_items)}" if context_items else "Starting workflow"
        
        # Build conversation history (last 6 messages for context)
        recent_messages = messages[-6:] if len(messages) > 6 else messages
        conversation_history = "\n".join([
            f"{'User' if isinstance(m, HumanMessage) else 'Assistant'}: {m.content}"
            for m in recent_messages
        ])
        
        # Ask LLM to extract the needed fields
        prompt = f"""You are helping a user complete a workflow by extracting information from their messages.

YOUR GOAL: Collect the required fields to help the user achieve their task.

CONVERSATION HISTORY (for context):
{conversation_history}

WORKFLOW STATE:
{context}

Fields needed: {', '.join(field_descriptions)}
Current user message: "{user_message}"

Extract the requested fields using the FULL conversation context:
- Look at the entire conversation history, not just the current message
- Use conversational understanding (e.g., "it's for me" + age 25 = adult appointment)
- Remember what the user said earlier (e.g., if they said "I need a laptop" earlier, product = laptop)
- Infer from context when appropriate (e.g., "just 2" = quantity: 2)
- IMPORTANT: If a field has valid_values, you MUST pick exactly one of those values (e.g., "computer" → "laptop")

Return ONLY a JSON object with extracted fields. Use null for fields you cannot determine.
{{"field_name": "value", ...}}"""

        try:
            response = self.model.invoke([HumanMessage(content=prompt)])
            extracted = self._extract_json(response.content)
            
            # Update data with extracted values
            data_updated = False
            for field in fields:
                field_name = field['name']
                value = extracted.get(field_name)
                if value and value != "null":
                    # Type conversion
                    if field.get('type') == 'integer':
                        value = int(value)
                    data[field_name] = value
                    data_updated = True
            
            if data_updated:
                return {**state, "data": data}
            return state
        except:
            return state
    
    def _create_question_node(self, step: dict) -> Callable:
        """Create a conversational question node that uses LLM to generate responses."""
        
        def node_fn(state: AgentState) -> AgentState:
            # If we already have all required data, skip this step
            if self._has_required_data(state, step):
                return state
            
            messages = list(state["messages"])
            
            # If there's a user message, try to extract from it
            if messages and isinstance(messages[-1], HumanMessage):
                extraction_result = self._extract_data(state, step, messages[-1].content)
                new_data = extraction_result.get('data', {})
                old_data = state.get('data', {})
                
                # If we successfully extracted data, check if we still need more for this step
                if new_data != old_data:
                    # Check if we now have ALL required data for this step
                    if self._has_required_data(extraction_result, step):
                        # All fields collected for this step - just return (acknowledgment happens at next step)
                        return extraction_result
                    else:
                        # Got some data but still need more - ask for the rest
                        conversational_prompt = self._generate_prompt(extraction_result, step)
                        result_messages = list(extraction_result["messages"])
                        result_messages.append(AIMessage(content=conversational_prompt))
                        return {**extraction_result, "messages": result_messages}
            
            # Either no user message, or extraction didn't get new data - ask a question
            conversational_prompt = self._generate_prompt(state, step)
            messages.append(AIMessage(content=conversational_prompt))
            return {**state, "messages": messages}
        
        return node_fn
    
    def _generate_prompt(self, state: AgentState, step: dict) -> str:
        """Generate a natural prompt by reading the workflow configuration."""
        extract_config = step.get('extract', {})
        data = state.get('data', {})
        step_description = step.get('description', 'Collect required information')
        workflow_name = self.workflow['workflow'].get('name', 'workflow')
        
        # What fields do we need?
        fields = extract_config.get('fields', [])
        missing_fields = [f for f in fields if not data.get(f['name'])]
        
        # Build field context
        field_details = []
        for f in missing_fields:
            field_str = f"- {f['name']} ({f.get('type', 'string')})"
            if 'format' in f:
                field_str += f" [format: {f['format']}]"
            field_details.append(field_str)
        
        # Build collected context
        collected = [f"{k}: {v}" for k, v in data.items() if v is not None]
        have_desc = "Already collected: " + ", ".join(collected) if collected else "Starting the workflow"
        
        # Generate natural prompt with LLM reading the workflow config
        system_prompt = f"""You are an AI assistant helping a user complete: {workflow_name}

YOUR ROLE: You're following a structured workflow. You understand the workflow definition and what each step is for.

CURRENT STEP PURPOSE: {step_description}

WORKFLOW PROGRESS:
{have_desc}

FIELDS NEEDED FOR THIS STEP:
{chr(10).join(field_details) if field_details else "All fields collected"}

Your job: Based on this step's purpose and the fields needed, generate a natural, conversational question to collect the missing information. Reference what you already know to show you're making progress.

Generate a friendly, brief message (1-2 sentences)."""

        try:
            response = self.model.invoke([HumanMessage(content=system_prompt)])
            return response.content.strip()
        except:
            return f"Please provide {', '.join([f['name'] for f in missing_fields])}"
    
    def _create_question_router(self, step: dict) -> Callable:
        """Route to next step if we have required data, otherwise wait for user input."""
        def router(state: AgentState) -> str:
            return "continue" if self._has_required_data(state, step) else "wait"
        return router
    
    def _create_response_node(self, step: dict) -> Callable:
        """Generic response node."""
        message = step['message']
        def node_fn(state: AgentState) -> AgentState:
            messages = list(state["messages"]) + [AIMessage(content=message)]
            
            # Clear fields if specified
            if 'clear_fields' in step:
                data = dict(state.get('data', {}))
                for field in step['clear_fields']:
                    data.pop(field, None)
                return {**state, "messages": messages, "data": data}
            
            return {**state, "messages": messages}
        return node_fn
    
    def _evaluate_condition(self, state: AgentState, condition: dict) -> bool:
        """Generic condition evaluation."""
        data = state.get('data', {})
        field_value = data.get(condition['field'])
        operator = condition['operator']
        expected = condition['value']
        
        # Evaluate main condition
        result = False
        if operator == 'equals':
            result = field_value == expected
        elif operator == 'not_equals':
            result = field_value != expected
        elif operator == 'less_than':
            result = field_value is not None and field_value < expected
        elif operator == 'greater_than':
            result = field_value is not None and field_value > expected
        elif operator == 'contains':
            result = field_value and expected in field_value
        
        # Check AND condition if present
        if result and 'and' in condition:
            and_cond = condition['and']
            and_value = data.get(and_cond['field'])
            and_op = and_cond['operator']
            and_expected = and_cond['value']
            
            if and_op == 'less_than':
                result = result and (and_value is not None and and_value < and_expected)
            elif and_op == 'greater_than':
                result = result and (and_value is not None and and_value > and_expected)
            elif and_op == 'equals':
                result = result and (and_value == and_expected)
        
        return result
    
    def _create_conditional_node(self, step: dict) -> Callable:
        """Conditional node - pass through, routing is done by router."""
        def node_fn(state: AgentState) -> AgentState:
            return state
        return node_fn
    
    def _create_conditional_router(self, step: dict) -> Callable:
        """Generic conditional router."""
        def router(state: AgentState) -> str:
            condition_met = self._evaluate_condition(state, step['condition'])
            return step.get('on_fail', 'end') if condition_met else step.get('on_success', 'end')
        return router
    
    def _create_tool_node(self, step: dict) -> Callable:
        """Generic tool node with validation error handling."""
        tool_name = step['tool_name']
        tool_params = step.get('tool_params', {})
        
        def node_fn(state: AgentState) -> AgentState:
            data = state.get('data', {})
            # Replace placeholders like {name} with actual values
            kwargs = {}
            for param, value in tool_params.items():
                if isinstance(value, str) and value.startswith('{') and value.endswith('}'):
                    field_name = value[1:-1]
                    field_value = data.get(field_name)
                    # Only include parameter if value is not None
                    if field_value is not None:
                        kwargs[param] = field_value
                else:
                    kwargs[param] = value
            
            try:
                result = TOOL_MAP[tool_name](**kwargs)
                messages = list(state["messages"]) + [AIMessage(content=result)]
                return {**state, "messages": messages, "workflow_complete": True}
            except Exception as e:
                # Tool validation failed - extract field name and provide helpful error
                error_str = str(e)
                
                # Parse validation error to find which field failed
                # Try to provide a helpful message with valid values
                if "validation error" in error_str.lower():
                    # Extract field name from error (usually first word after "validation error for")
                    import re
                    field_match = re.search(r"validation error.*?\n(\w+)", error_str)
                    if field_match:
                        failed_field = field_match.group(1)
                        # Find valid values for this field from workflow config
                        for wf_step in self.workflow['workflow']['steps']:
                            if wf_step.get('type') == 'question':
                                extract = wf_step.get('extract', {})
                                for field in extract.get('fields', []):
                                    if field['name'] == failed_field and 'valid_values' in field:
                                        valid = ', '.join(field['valid_values'])
                                        error_msg = f"Sorry, '{data.get(failed_field)}' is not valid. Please provide a valid {failed_field}: {valid}"
                                        messages = list(state["messages"]) + [AIMessage(content=error_msg)]
                                        # Clear the invalid field so we can re-collect it
                                        new_data = dict(data)
                                        new_data.pop(failed_field, None)
                                        return {**state, "messages": messages, "data": new_data, "workflow_complete": False}
                
                # Generic error message
                error_msg = f"Sorry, there was an error: {error_str}"
                messages = list(state["messages"]) + [AIMessage(content=error_msg)]
                return {**state, "messages": messages, "workflow_complete": False}
        return node_fn
    
    def _entry_router(self, state: AgentState) -> str:
        """Start from the first step - nodes handle skipping if data already exists."""
        steps = self.workflow['workflow']['steps']
        return steps[0]['id'] if steps else 'end'
    
    def _build_graph(self) -> StateGraph:
        """Build graph dynamically from workflow config."""
        graph = StateGraph(AgentState)
        steps = self.workflow['workflow']['steps']
        
        creators = {
            'question': self._create_question_node,
            'response': self._create_response_node,
            'conditional': self._create_conditional_node,
            'tool': self._create_tool_node
        }
        
        # Create nodes
        for step in steps:
            if step['type'] != 'final' and step['type'] in creators:
                graph.add_node(step['id'], creators[step['type']](step))
        
        # Entry router
        graph.add_node("__router__", lambda s: s)
        graph.set_entry_point("__router__")
        
        # Build entry routes dynamically
        entry_routes = {}
        for step in steps:
            if step['type'] in ['question', 'conditional', 'tool']:
                entry_routes[step['id']] = step['id']
        
        graph.add_conditional_edges("__router__", self._entry_router, entry_routes)
        
        # Add edges
        for step in steps:
            step_id, step_type = step['id'], step['type']
            
            if step_type == 'question':
                next_step = step.get('next', 'end')
                routes = {"continue": next_step if next_step != 'end' else END, "wait": END}
                graph.add_conditional_edges(step_id, self._create_question_router(step), routes)
            
            elif step_type == 'conditional':
                routes = {
                    step.get('on_fail'): step.get('on_fail') if step.get('on_fail') != 'end' else END,
                    step.get('on_success'): step.get('on_success') if step.get('on_success') != 'end' else END
                }
                graph.add_conditional_edges(step_id, self._create_conditional_router(step), routes)
            
            elif 'next' in step:
                next_step = step['next']
                graph.add_edge(step_id, END if next_step == 'end' else next_step)
        
        return graph.compile()
    
    def run(self, user_input: str = None) -> AgentState:
        """Run the agent."""
        initial_state = {
            "messages": [HumanMessage(content=user_input)] if user_input else [],
            "data": {},
            "workflow_complete": False
        }
        return self.graph.invoke(initial_state)
    
    def continue_conversation(self, state: AgentState, user_input: str) -> AgentState:
        """Continue conversation."""
        updated_state = {**state, "messages": list(state["messages"]) + [HumanMessage(content=user_input)]}
        return self.graph.invoke(updated_state)
