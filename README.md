# LangGraph Workflow Agent System

A **goal-oriented LLM agent** that uses workflows like tool calls. The agent understands it's helping users achieve goals and activates workflows (structured procedures) to complete tasks conversationally.

> 💡 **New to this?** Check out [QUICKSTART.md](QUICKSTART.md) for a 2-minute setup guide!  
> 🎯 **Architecture Deep Dive**: See [GOAL_ORIENTED_DESIGN.md](GOAL_ORIENTED_DESIGN.md) for the philosophy

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set your OpenAI API key
echo "OPENAI_API_KEY=sk-your-key-here" > .env

# 3. Run the agent (choose one)
python main.py              # CLI interface
langgraph dev              # LangGraph Studio (visual debugger)

# 4. Or run tests
bash run_tests.sh
```

## 📋 Available Workflows

| Workflow | Domain | Description | Test File |
|----------|--------|-------------|-----------|
| **Appointment Booking** | Healthcare | Schedule medical appointments with age validation and type selection | `test_live.py` |
| **Online Ordering** | E-commerce | Order products with quantity validation and bulk order handling | `test_ordering.py` |
| **Technical Support** | IT Helpdesk | Create support tickets with troubleshooting and priority routing | `test_support.py` |

## ✨ Key Features

- 🎯 **Goal-Oriented Design**: Like LLM tool-calling agents
  - Workflows are "tools" the agent activates to help users
  - LLM understands it's working toward a goal
  - Uses context and common sense, not keyword matching
  - Collects information conversationally to complete tasks
- 🎭 **Orchestrator Architecture**: Intelligent workflow selection
  - Free chat when no workflow is active
  - LLM-based intent detection (like tool selection)
  - Workflows activate when they help achieve user goals
  - Returns to chat mode after completion
- 🧠 **Single LLM Intelligence**: No pattern matching, no keywords
  - ONE LLM handles everything (routing, extraction, generation)
  - Understands context: "it's for me" + age 25 = adult appointment
  - Infers from conversation: "just 2" = quantity: 2
  - Natural language understanding throughout
- 📊 **YAML-Driven Workflows**: Simple configuration
  - Define: what fields to collect, validation rules, flow logic
  - LLM figures out: how to ask, how to extract, how to respond
  - No prompts needed in config - LLM generates naturally
- 🔀 **Graph-Enforced Flow**: LangGraph ensures structure
  - Conditional branching and validation
  - Loop-backs for error cases
  - Reliable execution path
- 🧪 **Well-Tested**: 11+ scenarios with automated tests

## 📁 Project Structure

```
langgraph-workflows/
├── workflows/          # YAML workflow definitions
│   ├── appointment_booking.yml
│   ├── online_ordering.yml
│   └── tech_support.yml
├── tests/              # Test suite
│   ├── test_*.py       # Individual workflow tests
│   ├── test_orchestrator.py  # Orchestrator tests
│   └── run_tests.py    # Master test runner
├── orchestrator.py     # Orchestrator agent (free chat + routing)
├── agent.py            # Generic workflow engine
├── tools.py            # Tool implementations
└── main.py             # Interactive CLI
```

## 🎮 Usage

### Interactive Mode

```bash
python main.py
```

The agent starts in **free chat mode**. Just tell it what you need:
- "I need to book a doctor's appointment" → Enters appointment booking workflow
- "I want to buy a laptop" → Enters online ordering workflow  
- "My computer isn't working" → Enters tech support workflow
- "What's the weather?" → Stays in free chat mode

The agent intelligently decides when to enter a workflow based on your intent!

### LangGraph Studio

```bash
# Install LangGraph CLI (if not already installed)
pip install langgraph-cli

# Start LangGraph Studio
langgraph dev
```

Then open the LangGraph Studio UI (usually at `http://localhost:8123`) to:
- 🎨 **Visualize the graph structure** - See the workflow as a flowchart
- 🐛 **Debug execution** - Step through each node
- 💬 **Test conversations** - Interactive chat interface
- 📊 **Inspect state** - View collected data at each step

Available graphs:
- `orchestrator` - Main orchestrator with free chat + workflow routing
- `appointment_booking` - Appointment booking workflow only
- `online_ordering` - Online ordering workflow only  
- `tech_support` - Tech support workflow only

### Run Tests

```bash
# All tests
bash run_tests.sh

# Specific workflow
cd tests
python test_live.py      # Appointment booking
python test_ordering.py  # Online ordering
python test_support.py   # Technical support
```

## 🔧 Creating a New Workflow

1. **Create YAML file** in `workflows/`
2. **Define steps** declaratively (describe WHAT and WHY, not HOW)
3. **Add tool** (if needed) to `tools.py`
4. **Add workflow** to orchestrator metadata
5. **Test** your workflow

### Minimal Example

```yaml
workflow:
  name: "Simple Survey"
  state_fields: ["name", "feedback"]
  
  steps:
    - id: "collect_name"
      type: "question"
      description: "Get the user's name for the survey"
      extract:
        fields:
          - name: "name"
            type: "string"
      next: "collect_feedback"
    
    - id: "collect_feedback"
      type: "question"
      description: "Understand how the user rates our service"
      extract:
        fields:
          - name: "feedback"
            type: "string"
      next: "submit"
    
    - id: "submit"
      type: "tool"
      tool_name: "submit_survey"
      tool_params:
        name: "{name}"
        feedback: "{feedback}"
      next: "end"
    
    - id: "end"
      type: "final"
```

**That's it!** The LLM reads the `description` to understand the purpose, sees what `fields` are needed, and generates natural questions. No hardcoded prompts, no patterns, no explicit instructions.

## 📖 Workflow Configuration

### Step Types

| Type | Purpose | Required Fields |
|------|---------|----------------|
| `question` | Collect information from user | `description`, `extract: {fields}`, `next` |
| `response` | Display message to user | `message`, `next` |
| `conditional` | Branch based on data | `condition`, `on_fail`, `on_success` |
| `tool` | Call a function to complete task | `tool_name`, `tool_params`, `next` |
| `final` | End workflow | None |

### Question Step Configuration

```yaml
- id: "step_name"
  type: "question"
  description: "Why we need this info (the LLM reads this)"
  extract:
    fields:
      - name: "field_name"
        type: "string"  # or "integer"
        format: "YYYY-MM-DD"  # optional, for hints
  next: "next_step"
```

The LLM reads the `description` to understand the purpose, sees what `fields` are needed, and naturally:
- Generates an appropriate question
- Extracts data from user responses using context
- Infers from conversational context ("it's for me" + age 25 = adult)

### Example Patterns

**Conditional with Loop-back:**
```yaml
- id: "validate"
  type: "conditional"
  condition:
    field: "age"
    operator: "less_than"
    value: 18
  on_fail: "show_error"    # Loops back
  on_success: "continue"

- id: "show_error"
  type: "response"
  message: "Must be 18 or older"
  clear_fields: ["age"]    # Clears for re-entry
  next: "collect_age"      # Loop back
```

## 🧪 Testing

All tests use shared utilities from `test_utils.py`:

```python
from test_utils import run_test_conversation

def test_my_workflow():
    run_test_conversation(
        "../workflows/my_workflow.yml",
        "Test Name",
        ["user input 1", "user input 2"],
        display_state_fn
    )
```

## 🏗️ Architecture

### Two-Layer Design

```
                    ORCHESTRATOR LAYER
User Input → Intent Detection → Chat or Workflow Route?
                                    ↓           ↓
                            Free Chat    Enter Workflow
                                              ↓
                                    WORKFLOW LAYER
                            Workflow Nodes → Tool Execution
                                  ↓
                            Complete → Back to Chat
```

**Orchestrator Layer:**
- **Free Chat Mode**: Natural conversation with LLM
- **Intent Detection**: LLM-based routing decision (like tool selection)
- **Workflow Routing**: Enters workflow when user intent matches
- **State Management**: Tracks current mode and workflow state

**Workflow Layer:**
- **StateGraph**: Dynamic graph built from YAML
- **Entry Router**: Smart routing based on collected data
- **Question Nodes**: Ask questions and extract data
- **Conditional Nodes**: Route based on conditions
- **Tool Nodes**: Execute functions and complete workflow

## 📦 Requirements

- Python 3.8+
- LangGraph
- LangChain
- OpenAI API key
- See `requirements.txt` for full list

## 🎯 Examples

**Appointment Booking Flow:**
```
Ask name/age → Ask type → Validate age → Ask datetime → Book
                ↓               ↓
            (pattern)    (conditional)
                           ↓ if fails
                       Show error → Loop back
```

**Support Ticket Flow:**
```
Ask info → Device → Issue → Check troubleshooting? 
                               ↓ no
                          Ask to restart → Loop back
                               ↓ yes
                           Assess urgency → Check premium? → Create ticket
                                              ↓ high, no premium
                                           Downgrade → Loop back
```

## 🤝 Contributing

1. Add workflows in `workflows/`
2. Add tools in `tools.py`
3. Add tests in `tests/`
4. Update README with new workflow

## 📄 License

MIT

---

**Built with:** LangGraph, LangChain, OpenAI GPT-4

**Key Concept:** Orchestrator Architecture - Workflows as "Tool Calls"
- Agent starts in free chat mode
- Intelligently routes into workflows based on intent
- Workflows execute like tool calls
- Returns to chat after completion
- YAML-driven + Generic engine = Scalable multi-domain AI
