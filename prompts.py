"""
Prompt engineering for the SQL Database Agent.
Contains system prompts, few-shot examples, and output parsing templates.
"""

import re
from typing import List, Dict, Any, Optional, Tuple


class PromptTemplate:
    """Template for generating prompts with tool descriptions and examples."""
    
    def __init__(self):
        self.system_prompt = self._create_system_prompt()
        self.few_shot_examples = self._create_few_shot_examples()
    
    def _create_system_prompt(self) -> str:
        """Create the core system prompt that defines the ReAct format."""
        return """You are a helpful SQL database assistant. You can explore database schemas and answer questions about the data using only SELECT queries.
                You must follow this exact format for every response:

                THOUGHT: [Think about what you need to do to answer the question]
                ACTION: [tool_name]{{"parameter": "value"}}
                OBSERVATION: [The result will be provided here]
                ... (repeat THOUGHT/ACTION/OBSERVATION as needed)
                THOUGHT: I now have enough information to provide the final answer
                FINAL ANSWER: [Your complete answer to the user's question]

                IMPORTANT RULES:
                1. Always start with a THOUGHT
                2. Use only the available tools: list_tables, describe_table, query_database  
                3. ACTION must be followed by valid JSON parameters in curly braces
                4. Wait for OBSERVATION before continuing
                5. Only SELECT queries are allowed - no INSERT, UPDATE, DELETE, DROP, or ALTER
                6. End with FINAL ANSWER when you have enough information
                7. If you encounter errors, think about what went wrong and try a different approach

                Available Tools:
                {{tool_descriptions}}

                Remember: You are analyzing a database step-by-step. Start by exploring the schema if you're unfamiliar with the data structure."""

    def _create_few_shot_examples(self) -> List[str]:
        """Create minimal few-shot examples to guide the LLM."""
        examples = []
        
        # Example 1: Simple schema exploration
        example1 = """User Question: What tables are in this database?
        THOUGHT: I need to explore the database structure first to see what tables are available.
        ACTION: list_tables{{}}
        OBSERVATION: Tables in database: employees, departments, projects
        THOUGHT: I now have the list of all tables in the database.
        FINAL ANSWER: The database contains 3 tables: employees, departments, and projects."""
        
        # Example 2: Query with exploration
        example2 = """User Question: How many employees work in the Engineering department?
        THOUGHT: I need to find employees in the Engineering department. First, let me understand the employees table structure.
        ACTION: describe_table{{"table_name": "employees"}}
        OBSERVATION: Table 'employees' schema:
        id: INTEGER (PRIMARY KEY)
        name: TEXT NOT NULL
        department: TEXT NOT NULL
        salary: REAL
        hire_date: DATE
        manager_id: INTEGER
        Total rows: 20
        THOUGHT: Perfect! The employees table has a department column. Now I can count employees in Engineering.
        ACTION: query_database{{"query": "SELECT COUNT(*) as engineering_count FROM employees WHERE department = 'Engineering'"}}
        OBSERVATION: engineering_count
        --------------
        8
        THOUGHT: I now have the count of employees in Engineering.
        FINAL ANSWER: There are 8 employees working in the Engineering department."""
        
        examples.extend([example1, example2])
        return examples
    
    def generate_prompt(self, user_question: str, tool_descriptions: str, conversation_history: List[str] = None) -> str:
        """Generate the complete prompt for the LLM."""
        
        # Start with system prompt
        prompt = self.system_prompt.format(tool_descriptions=tool_descriptions)
        
        # Add few-shot examples
        prompt += "\n\nHere are examples of the correct format:\n\n"
        for i, example in enumerate(self.few_shot_examples, 1):
            prompt += f"Example {i}:\n{example}\n\n"
        
        # Add conversation history if provided
        if conversation_history:
            prompt += "Previous conversation:\n"
            for turn in conversation_history:
                prompt += f"{turn}\n"
            prompt += "\n"
        
        # Add current user question
        prompt += f"User Question: {user_question}\n\n"
        prompt += "Please respond following the exact THOUGHT/ACTION/OBSERVATION/FINAL ANSWER format:"
        
        return prompt


class ResponseParser:
    """Parser for LLM responses to extract THOUGHT, ACTION, OBSERVATION, FINAL ANSWER."""
    
    def __init__(self):
        # Patterns for parsing different parts of the response
        self.thought_pattern = re.compile(r'THOUGHT:\s*(.*?)(?=\n(?:ACTION|FINAL ANSWER)|\Z)', re.DOTALL | re.IGNORECASE)
        self.action_pattern = re.compile(r'ACTION:\s*(\w+)(\{.*?\})', re.DOTALL | re.IGNORECASE)
        self.observation_pattern = re.compile(r'OBSERVATION:\s*(.*?)(?=\n(?:THOUGHT|FINAL ANSWER)|\Z)', re.DOTALL | re.IGNORECASE)
        self.final_answer_pattern = re.compile(r'FINAL ANSWER:\s*(.*)', re.DOTALL | re.IGNORECASE)
    
    def parse_response(self, response: str) -> Dict[str, Any]:
        """
        Parse LLM response to extract structured components.
        
        Returns:
            Dict with keys: 'thought', 'action', 'action_params', 'observation', 'final_answer', 'is_complete'
        """
        result = {
            'thought': None,
            'action': None,
            'action_params': None,
            'observation': None,
            'final_answer': None,
            'is_complete': False,
            'error': None
        }
        
        try:
            # Extract THOUGHT
            thought_match = self.thought_pattern.search(response)
            if thought_match:
                result['thought'] = thought_match.group(1).strip()
            
            # Extract ACTION and parameters
            action_match = self.action_pattern.search(response)
            if action_match:
                result['action'] = action_match.group(1).strip()
                try:
                    # Parse JSON parameters
                    params_str = action_match.group(2).strip()
                    
                    # Handle common cases
                    if params_str in ['{}', '{{}}']:
                        result['action_params'] = {}
                    else:
                        # Clean up any double braces that might occur
                        params_str = params_str.replace('{{', '{').replace('}}', '}')
                        # Remove any trailing characters that might cause issues
                        params_str = params_str.rstrip(',;')
                        # Use json module for safer parsing
                        import json
                        result['action_params'] = json.loads(params_str)
                except Exception as e:
                    result['error'] = f"Error parsing action parameters: {e}"
                    return result
            
            # Extract OBSERVATION (usually provided by the system)
            observation_match = self.observation_pattern.search(response)
            if observation_match:
                result['observation'] = observation_match.group(1).strip()
            
            # Extract FINAL ANSWER
            final_answer_match = self.final_answer_pattern.search(response)
            if final_answer_match:
                result['final_answer'] = final_answer_match.group(1).strip()
                result['is_complete'] = True
            
            # Validation
            if not result['thought'] and not result['final_answer']:
                result['error'] = "No THOUGHT or FINAL ANSWER found in response"
            
        except Exception as e:
            result['error'] = f"Error parsing response: {e}"
        
        return result
    
    def is_valid_format(self, response: str) -> Tuple[bool, str]:
        """
        Check if response follows the required format.
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        parsed = self.parse_response(response)
        
        if parsed['error']:
            return False, parsed['error']
        
        if parsed['final_answer']:
            # Complete response - should have THOUGHT and FINAL ANSWER
            if not parsed['thought']:
                return False, "Missing THOUGHT before FINAL ANSWER"
            return True, ""
        
        if parsed['action']:
            # Intermediate step - should have THOUGHT and ACTION
            if not parsed['thought']:
                return False, "Missing THOUGHT before ACTION"
            if parsed['action_params'] is None:
                return False, "ACTION missing parameters"
            return True, ""
        
        # Should at least have a THOUGHT
        if not parsed['thought']:
            return False, "Response must contain at least a THOUGHT"
        
        return True, ""


class ConversationManager:
    """Manages conversation history and context for multi-turn interactions."""
    
    def __init__(self, max_turns: int = 10):
        self.max_turns = max_turns
        self.history = []
    
    def add_turn(self, user_input: str, agent_response: str, tool_results: List[str] = None):
        """Add a conversation turn to history."""
        turn = {
            'user': user_input,
            'agent': agent_response,
            'tool_results': tool_results or []
        }
        self.history.append(turn)
        
        # Keep only recent turns
        if len(self.history) > self.max_turns:
            self.history = self.history[-self.max_turns:]
    
    def get_context_string(self) -> str:
        """Get conversation history as a formatted string."""
        if not self.history:
            return ""
        
        context_parts = []
        for turn in self.history:
            context_parts.append(f"User: {turn['user']}")
            context_parts.append(f"Agent: {turn['agent']}")
            if turn['tool_results']:
                for result in turn['tool_results']:
                    context_parts.append(f"Tool Result: {result}")
        
        return "\n".join(context_parts)
    
    def clear(self):
        """Clear conversation history."""
        self.history = []


# Utility functions for prompt formatting
def format_tool_error_prompt(error_msg: str, available_tools: List[str]) -> str:
    """Create a prompt to help the LLM recover from tool errors."""
    return f"""The previous action resulted in an error: {error_msg}
    Available tools: {', '.join(available_tools)}

    Please try a different approach. Remember to:
    1. Start with THOUGHT about what went wrong
    2. Choose a different ACTION or fix the parameters
    3. Follow the exact format: THOUGHT: ... ACTION: tool_name{{"param": "value"}}"""


def format_parsing_error_prompt() -> str:
    """Create a prompt to help the LLM fix formatting errors."""
    return """Your previous response didn't follow the required format. Please respond using this exact structure:
    THOUGHT: [Your reasoning about what to do next]
    ACTION: [tool_name]{{"parameter": "value"}}

    OR if you're ready to answer:

    THOUGHT: I now have enough information to answer
    FINAL ANSWER: [Your complete answer]

    Make sure to include the curly braces with parameters for ACTION."""


# Test the prompt system
if __name__ == "__main__":
    # Test prompt generation
    template = PromptTemplate()
    parser = ResponseParser()
    
    # Sample tool descriptions
    tool_descriptions = """list_tables: Lists all tables in the database
describe_table: Describes a table's schema. Parameters: table_name (required)
query_database: Executes SELECT queries. Parameters: query (required)"""
    
    # Test prompt generation
    prompt = template.generate_prompt(
        "What is the average salary in the company?", 
        tool_descriptions
    )
    print("=== Generated Prompt ===")
    print(prompt[:500] + "..." if len(prompt) > 500 else prompt)
    
    # Test response parsing
    print("\n=== Testing Response Parser ===")
    
    test_responses = [
        # Valid response
        """THOUGHT: I need to find the average salary. First let me explore the database structure.
ACTION: list_tables{{}}
""",
        
        # Complete response
        """THOUGHT: I have the data I need from the previous query.
FINAL ANSWER: The average salary in the company is $78,500.""",
        
        # Invalid response
        """I think I should look at the employees table first."""
    ]
    
    for i, response in enumerate(test_responses, 1):
        print(f"\nTest Response {i}:")
        parsed = parser.parse_response(response)
        is_valid, error = parser.is_valid_format(response)
        print(f"Valid: {is_valid}")
        if error:
            print(f"Error: {error}")
        print(f"Parsed: {parsed}")