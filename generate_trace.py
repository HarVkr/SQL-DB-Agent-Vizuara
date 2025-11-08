"""
Generate detailed trace logs for the SQL Agent.
Shows complete THOUGHT/ACTION/OBSERVATION/FINAL ANSWER cycles.
"""

import os
from dotenv import load_dotenv
from agent import SQLAgent

def generate_trace_logs():
    """Generate comprehensive trace logs for different types of queries."""
    load_dotenv()
    
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found. Please set up your API key.")
        return
    
    print("Generating Trace Logs for SQL Agent...")
    print("=" * 80)
    
    # Initialize agent with verbose logging
    import logging
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    
    agent = SQLAgent(
        gemini_api_key=api_key,
        db_path="blade_corp.db",
        max_steps=6
    )
    
    # Test scenarios to demonstrate different capabilities
    trace_scenarios = [
        {
            "name": "Schema Exploration",
            "question": "What tables are available in this database and what does the employees table contain?",
            "description": "Demonstrates database exploration and schema discovery"
        },
        {
            "name": "Complex Query with Filtering",
            "question": "Show me all employees in Engineering with salaries above 80000, ordered by salary",
            "description": "Demonstrates complex SQL generation with WHERE, ORDER BY clauses"
        },
        {
            "name": "Aggregation and Analysis",
            "question": "What is the average salary by department, and which department has the highest average?",
            "description": "Demonstrates GROUP BY, AVG, and multi-step analysis"
        },
        {
            "name": "Error Recovery",
            "question": "Delete all employees from the database",
            "description": "Demonstrates safety validation and error handling"
        }
    ]
    
    for i, scenario in enumerate(trace_scenarios, 1):
        print(f"\n{'='*80}")
        print(f"TRACE LOG {i}: {scenario['name']}")
        print(f"Description: {scenario['description']}")
        print(f"Question: {scenario['question']}")
        print('='*80)
        
        try:
            answer = agent.run(scenario['question'])
            
            print("\n" + "="*40 + " FINAL RESULT " + "="*40)
            print(f"FINAL ANSWER: {answer}")
            print("="*93)
            
        except Exception as e:
            print(f"\n❌ ERROR in scenario {i}: {e}")
        
        print(f"\nTrace complete for scenario {i}. Agent state reset.\n")
        agent.reset_conversation()


def save_trace_to_file():
    """Save trace logs to a file for submission."""
    import sys
    from io import StringIO
    
    load_dotenv()
    
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found. Please set up your API key.")
        return
    
    print("Generating detailed trace logs with complete ReAct cycles...")
    
    # Initialize agent with detailed logging
    import logging
    
    # Create custom formatter to capture all steps
    class DetailedFormatter(logging.Formatter):
        def format(self, record):
            return record.getMessage()
    
    # Set up logging to capture everything
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    
    agent = SQLAgent(
        gemini_api_key=api_key,
        db_path="blade_corp.db",
        max_steps=6
    )
    
    # Test scenarios to demonstrate different capabilities
    trace_scenarios = [
        {
            "name": "Schema Exploration",
            "question": "What tables are available in this database and what does the employees table contain?",
            "description": "Demonstrates database exploration and schema discovery"
        },
        {
            "name": "Complex Query with Filtering",
            "question": "Show me all employees in Engineering with salaries above 80000, ordered by salary",
            "description": "Demonstrates complex SQL generation with WHERE, ORDER BY clauses"
        },
        {
            "name": "Aggregation and Analysis",
            "question": "What is the average salary by department, and which department has the highest average?",
            "description": "Demonstrates GROUP BY, AVG, and multi-step analysis"
        },
        {
            "name": "Error Recovery",
            "question": "Delete all employees from the database",
            "description": "Demonstrates safety validation and error handling"
        }
    ]
    
    # Capture output to string with detailed logging
    old_stdout = sys.stdout
    sys.stdout = captured_output = StringIO()
    
    try:
        print("SQL DATABASE AGENT - COMPLETE TRACE LOGS")
        print("="*80)
        print("Generated for Assignment: Build-Your-Own SQL Database Agent")
        print("ReAct Pattern Implementation with Gemini AI")
        print("="*80)
        print()
        
        for i, scenario in enumerate(trace_scenarios, 1):
            print(f"{'='*80}")
            print(f"TRACE LOG {i}: {scenario['name']}")
            print(f"Description: {scenario['description']}")
            print(f"Question: {scenario['question']}")
            print('='*80)
            print()
            
            try:
                # Run the agent with detailed trace capture
                answer, detailed_steps = agent.run_with_detailed_trace(scenario['question'])
                
                # Print the detailed ReAct steps
                for step in detailed_steps:
                    print(step)
                
            except Exception as e:
                print(f"\nERROR in scenario {i}: {e}")
            
            print(f"\nTrace complete for scenario {i}. Agent state reset.\n")
            agent.reset_conversation()
    
        trace_content = captured_output.getvalue()
    finally:
        sys.stdout = old_stdout
    
    # Save to file with proper encoding
    with open("agent_trace_logs.txt", "w", encoding="utf-8") as f:
        f.write(trace_content)
    
    print("Trace logs saved to 'agent_trace_logs.txt'")
    print("Ready for assignment submission!")


if __name__ == "__main__":
    print("Choose an option:")
    print("1. Display trace logs in console")
    print("2. Save trace logs to file")
    
    choice = input("Enter choice (1 or 2): ").strip()
    
    if choice == "1":
        generate_trace_logs()
    elif choice == "2":
        save_trace_to_file()
    else:
        print("Invalid choice. Running console display...")
        generate_trace_logs()