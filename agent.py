"""
Core SQL Database Agent implementation using ReAct pattern.
Integrates LLM (Gemini), tools, and prompt engineering for database queries.
"""

import time
import logging
import google.generativeai as genai
from typing import Dict, Any, List, Optional
from tools import ToolRegistry
from prompts import PromptTemplate, ResponseParser, ConversationManager, format_tool_error_prompt, format_parsing_error_prompt


class SQLAgent:
    """
    SQL Database Agent that uses ReAct pattern to answer questions about database.
    Supports schema exploration, query execution, and natural language interaction.
    """
    
    def __init__(self, gemini_api_key: str, db_path: str, max_steps: int = 10, 
                 model_name: str = "gemini-2.5-flash"):
        """
        Initialize the SQL Agent.
        
        Args:
            gemini_api_key: Google AI API key for Gemini
            db_path: Path to SQLite database file
            max_steps: Maximum steps in ReAct loop (default: 10)
            model_name: Gemini model to use (default: gemini-2.5-flash)
        """
        # Configure Gemini
        genai.configure(api_key=gemini_api_key)
        self.model = genai.GenerativeModel(model_name)
        
        # Initialize components
        self.tools = ToolRegistry(db_path)
        self.prompt_template = PromptTemplate()
        self.parser = ResponseParser()
        self.conversation_manager = ConversationManager()
        
        # Configuration
        self.max_steps = max_steps
        self.db_path = db_path
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Generation config for consistent responses
        self.generation_config = {
            'temperature': 0.1,  # Low temperature for consistent reasoning
            'top_p': 0.95,
            'top_k': 64,
            'max_output_tokens': 2048,
        }
    
    def run_with_detailed_trace(self, user_question: str):
        """
        Run the agent with detailed trace logging showing complete ReAct steps.
        
        Returns:
            Tuple of (final_answer, detailed_trace_steps)
        """
        self.logger.info(f"Processing question: {user_question}")
        
        step = 0
        detailed_trace = []
        detailed_trace.append(f"USER QUESTION: {user_question}")
        detailed_trace.append("")
        
        current_observation = None
        
        while step < self.max_steps:
            step += 1
            detailed_trace.append(f"=== STEP {step} ===")
            
            try:
                # Generate prompt
                prompt = self._generate_step_prompt(
                    user_question, [], current_observation
                )
                
                # Call LLM
                llm_response = self._call_llm_with_retry(prompt)
                
                # Parse response
                parsed = self.parser.parse_response(llm_response)
                
                # Add parsed components to trace
                if parsed['thought']:
                    detailed_trace.append(f"THOUGHT: {parsed['thought']}")
                
                if parsed['action']:
                    detailed_trace.append(f"ACTION: {parsed['action']}{parsed['action_params']}")
                    
                    # Execute tool
                    tool_result = self._execute_tool_safely(
                        parsed['action'], parsed['action_params']
                    )
                    detailed_trace.append(f"OBSERVATION: {tool_result}")
                    current_observation = tool_result
                
                if parsed['final_answer']:
                    detailed_trace.append(f"FINAL ANSWER: {parsed['final_answer']}")
                    detailed_trace.append("")
                    return parsed['final_answer'], detailed_trace
                
                detailed_trace.append("")
                
            except Exception as e:
                detailed_trace.append(f"ERROR in step {step}: {e}")
                break
        
        # Max steps reached
        final_response = f"Max steps ({self.max_steps}) reached. Unable to complete the task."
        detailed_trace.append(f"FINAL ANSWER: {final_response}")
        return final_response, detailed_trace

    def run(self, user_question: str) -> str:
        """
        Main entry point - run the ReAct loop to answer user question.
        
        Args:
            user_question: Natural language question about the database
            
        Returns:
            Final answer as string
        """
        self.logger.info(f"Processing question: {user_question}")
        
        step = 0
        conversation_turns = []
        current_observation = None
        
        while step < self.max_steps:
            step += 1
            self.logger.info(f"Step {step}/{self.max_steps}")
            
            try:
                # Generate prompt with current context
                prompt = self._generate_step_prompt(
                    user_question, conversation_turns, current_observation
                )
                
                # Call LLM
                llm_response = self._call_llm_with_retry(prompt)
                self.logger.info(f"LLM Response: {llm_response[:200]}...")
                
                # Parse response
                parsed = self.parser.parse_response(llm_response)
                
                # Handle parsing errors
                if parsed['error']:
                    self.logger.warning(f"Parsing error: {parsed['error']}")
                    error_prompt = format_parsing_error_prompt()
                    llm_response = self._call_llm_with_retry(error_prompt)
                    parsed = self.parser.parse_response(llm_response)
                    
                    # If still error, continue with next step
                    if parsed['error']:
                        conversation_turns.append(f"Step {step}: Parsing failed, continuing...")
                        continue
                
                # Add thought to conversation
                if parsed['thought']:
                    conversation_turns.append(f"THOUGHT: {parsed['thought']}")
                
                # Check if we have final answer
                if parsed['final_answer']:
                    self.logger.info("Received final answer")
                    self._log_trace(user_question, conversation_turns, parsed['final_answer'])
                    return parsed['final_answer']
                
                # Execute action if present
                if parsed['action']:
                    tool_result = self._execute_tool_safely(
                        parsed['action'], parsed['action_params']
                    )
                    conversation_turns.append(f"ACTION: {parsed['action']}{parsed['action_params']}")
                    conversation_turns.append(f"OBSERVATION: {tool_result}")
                    current_observation = tool_result
                
            except Exception as e:
                self.logger.error(f"Step {step} failed: {e}")
                conversation_turns.append(f"Step {step}: Error occurred - {str(e)}")
        
        # Max steps reached - return best attempt
        final_response = self._format_partial_result(user_question, conversation_turns)
        self._log_trace(user_question, conversation_turns, final_response)
        return final_response
    
    def _generate_step_prompt(self, user_question: str, conversation_turns: List[str], 
                             current_observation: Optional[str]) -> str:
        """Generate prompt for current step in ReAct loop."""
        # Build conversation history
        conversation_history = []
        if conversation_turns:
            conversation_history = ["\n".join(conversation_turns)]
        
        # Add current observation if present
        if current_observation:
            conversation_history.append(f"OBSERVATION: {current_observation}")
        
        return self.prompt_template.generate_prompt(
            user_question,
            self.tools.get_tool_descriptions(),
            conversation_history
        )
    
    def _call_llm_with_retry(self, prompt: str, max_retries: int = 3) -> str:
        """
        Call Gemini API with exponential backoff retry logic.
        
        Args:
            prompt: Input prompt for the model
            max_retries: Maximum number of retry attempts
            
        Returns:
            Generated text response
            
        Raises:
            Exception: If all retries fail
        """
        last_exception = None
        
        for attempt in range(max_retries):
            try:
                self.logger.debug(f"LLM call attempt {attempt + 1}")
                
                response = self.model.generate_content(
                    prompt,
                    generation_config=self.generation_config
                )
                
                if response.text:
                    return response.text.strip()
                else:
                    raise Exception("Empty response from Gemini")
                    
            except Exception as e:
                last_exception = e
                self.logger.warning(f"LLM call attempt {attempt + 1} failed: {e}")
                
                if attempt < max_retries - 1:
                    # Exponential backoff: 1s, 2s, 4s
                    wait_time = 2 ** attempt
                    self.logger.info(f"Waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                else:
                    self.logger.error("All LLM retry attempts failed")
        
        raise Exception(f"LLM API failed after {max_retries} attempts: {last_exception}")
    
    def _execute_tool_safely(self, tool_name: str, tool_params: Dict[str, Any]) -> str:
        """
        Execute tool with error handling and recovery.
        
        Args:
            tool_name: Name of tool to execute
            tool_params: Parameters for the tool
            
        Returns:
            Tool execution result or error message
        """
        try:
            result = self.tools.call_tool(tool_name, **tool_params)
            self.logger.info(f"Tool {tool_name} executed successfully")
            return result
            
        except Exception as e:
            error_msg = f"Tool execution failed: {str(e)}"
            self.logger.error(error_msg)
            
            # Generate helpful error message for LLM
            available_tools = self.tools.get_tool_names()
            error_guidance = format_tool_error_prompt(error_msg, available_tools)
            
            return f"Error: {error_msg}\n\nSuggestion: {error_guidance}"
    
    def _format_partial_result(self, user_question: str, conversation_turns: List[str]) -> str:
        """
        Format partial result when max steps reached.
        
        Args:
            user_question: Original user question
            conversation_turns: List of conversation steps
            
        Returns:
            Formatted partial result
        """
        summary = f"""I reached the maximum number of steps ({self.max_steps}) while trying to answer your question: "{user_question}"

Here's what I discovered:

"""
        
        # Extract key insights from conversation
        insights = []
        for turn in conversation_turns:
            if turn.startswith("OBSERVATION:") and "Error:" not in turn:
                insights.append(turn.replace("OBSERVATION: ", "• "))
        
        if insights:
            summary += "Key findings:\n" + "\n".join(insights[-3:])  # Last 3 insights
        else:
            summary += "I was unable to gather sufficient information to answer your question."
        
        summary += f"\n\nTo get a complete answer, you might want to rephrase your question or break it into smaller parts."
        
        return summary
    
    def _log_trace(self, question: str, conversation_turns: List[str], final_answer: str):
        """Log the complete trace for debugging and audit purposes."""
        trace = f"""
=== SQL Agent Trace ===
Question: {question}

Detailed ReAct Steps:
{chr(10).join(conversation_turns)}

Final Answer: {final_answer}
========================
"""
        self.logger.info(trace)
    
    def reset_conversation(self):
        """Reset conversation history for new session."""
        self.conversation_manager.clear()
        self.logger.info("Conversation reset")
    
    def get_available_tools(self) -> List[str]:
        """Get list of available tools."""
        return self.tools.get_tool_names()
    
    def get_tool_descriptions(self) -> str:
        """Get formatted descriptions of all tools."""
        return self.tools.get_tool_descriptions()


# Example usage and testing
if __name__ == "__main__":
    import os
    
    # You'll need to set your Gemini API key
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Please set GEMINI_API_KEY environment variable")
        print("Get your API key from: https://makersuite.google.com/app/apikey")
        exit(1)
    
    # Initialize agent
    agent = SQLAgent(
        gemini_api_key=api_key,
        db_path="blade_corp.db",
        max_steps=8
    )
    
    # Test questions
    test_questions = [
        "What tables are in this database?",
        "How many employees work in the Engineering department?",
        "What is the average salary of all employees?"
    ]
    
    print("=== SQL Database Agent Test ===")
    print(f"Available tools: {', '.join(agent.get_available_tools())}")
    print()
    
    for i, question in enumerate(test_questions, 1):
        print(f"Question {i}: {question}")
        try:
            answer = agent.run(question)
            print(f"Answer: {answer}")
        except Exception as e:
            print(f"Error: {e}")
        print("-" * 50)
        agent.reset_conversation()