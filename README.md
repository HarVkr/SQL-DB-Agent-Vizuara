# SQL Database Agent - Build Your Own Agent From Scratch

A lightweight SQL Database Agent built entirely from scratch using the ReAct (Reasoning + Acting) pattern. This agent interprets natural language questions and interacts with SQLite databases using only SELECT queries.

## Purpose

This agent demonstrates a complete implementation of the ReAct pattern without using any agent frameworks (LangChain, SmolAgents, etc.). It can:

- Explore database schemas (list tables, describe structure)
- Answer natural language questions about data
- Execute safe SQL SELECT-only queries
- Provide step-by-step reasoning traces
- Handle errors and edge cases gracefully

## How to Run

### 1. Setup Environment

```bash
# Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# Install dependencies
pip install google-generativeai python-dotenv
```

### 2. Get Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Create `.env` file:

```
GEMINI_API_KEY=your_api_key_here
```

### 3. Create Sample Database

```bash
python db_create.py
```

### 4. Run the Agent

```bash
# Interactive testing
python test_agent.py

# Run unit tests  
python test_unit.py

# Run integration tests
python test_integration.py

# Generate trace logs
python generate_trace.py
```

## Available Tools

### `list_tables()`

- **Description**: Lists all tables in the database
- **Parameters**: None
- **Returns**: Comma-separated list of table names

### `describe_table(table_name)`

- **Description**: Shows table schema and row count
- **Parameters**: `table_name` (string, required)
- **Returns**: Column definitions, types, constraints, and total rows

### `query_database(query)`

- **Description**: Executes SELECT queries with safety validation
- **Parameters**: `query` (string, required)
- **Returns**: Formatted table results or error message

## Example Usage

```python
from agent import SQLAgent

# Initialize agent
agent = SQLAgent(
    gemini_api_key="your-api-key",
    db_path="blade_corp.db"
)

# Ask questions
answer = agent.run("How many employees work in Engineering?")
print(answer)
# Output: "There are 8 employees working in the Engineering department."
```

## Safety Features

- **SELECT-only**: Blocks INSERT, UPDATE, DELETE, DROP, ALTER statements
- **Row limits**: Auto-adds LIMIT 100 to prevent huge result sets
- **Input validation**: Prevents SQL injection on table/column names
- **Error recovery**: Helpful suggestions for common mistakes
- **Step limits**: Prevents infinite loops (max 10 steps)

## File Structure

```
├── agent.py           # Main SQLAgent class with ReAct loop
├── tools.py           # Database tools and ToolRegistry
├── prompts.py         # Prompt templates and response parsing
├── db_create.py       # Sample database creation
├── test_agent.py      # Interactive testing script
├── test_unit.py       # Unit tests (9 tests)
├── test_integration.py # Integration tests with real DB
├── generate_trace.py  # Trace log generation
├── blade_corp.db      # Sample SQLite database
├── .env               # API key configuration
└── README.md          # This file
```

## Test Coverage

**Unit Tests (9 tests)**:

- Tool registry initialization
- Schema discovery tools
- Query execution and aggregation
- SQL safety validation
- Response parsing
- Error handling

**Integration Tests (5 tests)**:

- Real database structure validation
- Complete agent workflow
- Complex query execution
- Multi-step reasoning

## Example Trace

```
Question: How many employees work in Engineering?

THOUGHT: I need to find employees in the Engineering department. 
First, let me understand the employees table structure.
ACTION: describe_table{"table_name": "employees"}
OBSERVATION: Table 'employees' schema:
  id: INTEGER (PRIMARY KEY)
  name: TEXT NOT NULL
  department: TEXT NOT NULL
  ...
THOUGHT: Perfect! Now I can count Engineering employees.
ACTION: query_database{"query": "SELECT COUNT(*) FROM employees WHERE department = 'Engineering'"}
OBSERVATION: count: 8
THOUGHT: I have the answer.
FINAL ANSWER: There are 8 employees working in the Engineering department.
```

## One-Line Command

```bash
python test_agent.py
```

## Architecture

- **Agent Class**: ReAct loop orchestration, LLM communication, error handling
- **Tool System**: Modular database operations with safety validation
- **Prompt Engine**: ReAct format enforcement, few-shot examples, parsing
- **Utilities**: SQL validation, result formatting, conversation management
