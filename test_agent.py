"""
Test script for the SQL Database Agent.
Demonstrates how to use the agent with Gemini API.
"""

import os
from dotenv import load_dotenv
load_dotenv()
from agent import SQLAgent

def main():
    """Test the SQL Agent with sample questions."""
    
    # Check for API key
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("❌ GEMINI_API_KEY not found!")
        print("\nTo get your free API key:")
        print("1. Go to: https://makersuite.google.com/app/apikey")
        print("2. Create a new API key")
        print("3. Set environment variable:")
        print("   Windows: set GEMINI_API_KEY=your_api_key_here")
        print("   Linux/Mac: export GEMINI_API_KEY=your_api_key_here")
        print("\nOr enter it manually:")
        api_key = input("Enter your Gemini API key: ").strip()
        if not api_key:
            print("No API key provided. Exiting.")
            return
    
    print("🔧 Initializing SQL Agent...")
    
    try:
        # Initialize agent
        agent = SQLAgent(
            gemini_api_key=api_key,
            db_path="blade_corp.db",
            max_steps=8
        )
        
        print("✅ Agent initialized successfully!")
        print(f"📊 Available tools: {', '.join(agent.get_available_tools())}")
        print()
        
        # Test questions from simple to complex
        test_questions = [
            "What tables are in this database?",
            "Show me the structure of the employees table.",
            "How many employees work in the Engineering department?",
            "What is the average salary across all employees?",
            "List the top 5 highest paid employees."
        ]
        
        print("🚀 Starting agent tests...\n")
        
        for i, question in enumerate(test_questions, 1):
            print(f"📝 Question {i}: {question}")
            print("-" * 60)
            
            try:
                answer = agent.run(question)
                print(f"🤖 Answer: {answer}")
                
            except Exception as e:
                print(f"❌ Error: {e}")
            
            print("\n" + "=" * 60 + "\n")
            
            # Reset conversation for each question
            agent.reset_conversation()
        
        print("✅ All tests completed!")
        
    except Exception as e:
        print(f"❌ Failed to initialize agent: {e}")
        print("\nCommon issues:")
        print("- Invalid API key")
        print("- Network connection problems")
        print("- Database file not found (run db_create.py first)")

if __name__ == "__main__":
    main()