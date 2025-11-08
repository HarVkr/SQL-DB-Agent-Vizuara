"""
Unit tests for SQL Database Agent.
Tests schema discovery, query execution, and error recovery.
"""

import unittest
import tempfile
import sqlite3
import os
from unittest.mock import Mock, patch
from agent import SQLAgent
from tools import ToolRegistry
from prompts import ResponseParser


class TestSQLAgent(unittest.TestCase):
    """Test cases for SQL Database Agent functionality."""
    
    @classmethod
    def setUpClass(cls):
        """Set up test database and agent."""
        # Create a temporary test database
        cls.test_db = "test_database.db"
        cls._create_test_database()
        
        # Mock API key for testing
        cls.mock_api_key = "test_api_key_12345"
    
    @classmethod
    def _create_test_database(cls):
        """Create a small test database for unit tests."""
        conn = sqlite3.connect(cls.test_db)
        cursor = conn.cursor()
        
        # Create test table
        cursor.execute('''
        CREATE TABLE test_employees (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            department TEXT,
            salary REAL
        )
        ''')
        
        # Insert test data
        test_data = [
            (1, 'Alice Smith', 'Engineering', 90000),
            (2, 'Bob Jones', 'Marketing', 75000),
            (3, 'Carol Brown', 'Engineering', 95000),
        ]
        cursor.executemany(
            'INSERT INTO test_employees VALUES (?, ?, ?, ?)', 
            test_data
        )
        
        conn.commit()
        conn.close()
    
    @classmethod
    def tearDownClass(cls):
        """Clean up test database."""
        if os.path.exists(cls.test_db):
            os.remove(cls.test_db)
    
    def test_tool_registry_initialization(self):
        """Test 1: Schema Discovery - Tool registry loads correctly."""
        registry = ToolRegistry(self.test_db)
        
        # Check all required tools are available
        expected_tools = ['list_tables', 'describe_table', 'query_database']
        actual_tools = registry.get_tool_names()
        
        for tool in expected_tools:
            self.assertIn(tool, actual_tools, f"Tool {tool} not found in registry")
    
    def test_list_tables_tool(self):
        """Test 2: Schema Discovery - list_tables returns correct tables."""
        registry = ToolRegistry(self.test_db)
        
        result = registry.call_tool('list_tables')
        
        # Should find our test table
        self.assertIn('test_employees', result)
        self.assertNotIn('Error:', result)
    
    def test_describe_table_tool(self):
        """Test 3: Schema Discovery - describe_table returns schema info."""
        registry = ToolRegistry(self.test_db)
        
        result = registry.call_tool('describe_table', table_name='test_employees')
        
        # Check schema information is present
        self.assertIn('id: INTEGER', result)
        self.assertIn('name: TEXT', result)
        self.assertIn('department: TEXT', result)
        self.assertIn('salary: REAL', result)
        self.assertIn('Total rows: 3', result)
    
    def test_query_database_simple_aggregation(self):
        """Test 4: Simple Aggregation - COUNT and AVG queries work."""
        registry = ToolRegistry(self.test_db)
        
        # Test COUNT query
        count_result = registry.call_tool(
            'query_database', 
            query='SELECT COUNT(*) as total FROM test_employees'
        )
        self.assertIn('3', count_result)  # Should have 3 employees
        
        # Test AVG query  
        avg_result = registry.call_tool(
            'query_database',
            query='SELECT AVG(salary) as avg_salary FROM test_employees'
        )
        self.assertIn('86666', avg_result)  # (90000+75000+95000)/3
    
    def test_sql_safety_validation(self):
        """Test 5: Error Recovery - SQL safety prevents dangerous queries."""
        registry = ToolRegistry(self.test_db)
        
        # Test that dangerous queries are blocked
        dangerous_queries = [
            'DELETE FROM test_employees',
            'DROP TABLE test_employees',
            'INSERT INTO test_employees VALUES (4, "Hacker", "Evil", 0)',
            'UPDATE test_employees SET salary = 0'
        ]
        
        for query in dangerous_queries:
            result = registry.call_tool('query_database', query=query)
            self.assertIn('Error:', result, f"Dangerous query not blocked: {query}")
            self.assertIn('Only SELECT queries are allowed', result)
    
    def test_response_parser(self):
        """Test 6: Response Parser handles valid ReAct format."""
        parser = ResponseParser()
        
        # Test valid response with action
        valid_response = """THOUGHT: I need to check the database structure.
ACTION: list_tables{}
"""
        
        parsed = parser.parse_response(valid_response)
        
        self.assertIsNone(parsed['error'])
        self.assertEqual(parsed['action'], 'list_tables')
        self.assertEqual(parsed['action_params'], {})
        self.assertIn('database structure', parsed['thought'])
        self.assertFalse(parsed['is_complete'])
    
    def test_response_parser_final_answer(self):
        """Test 7: Response Parser handles final answers correctly."""
        parser = ResponseParser()
        
        # Test complete response with final answer
        complete_response = """THOUGHT: I have all the information needed.
FINAL ANSWER: The database contains 3 employees."""
        
        parsed = parser.parse_response(complete_response)
        
        self.assertIsNone(parsed['error'])
        self.assertTrue(parsed['is_complete'])
        self.assertEqual(parsed['final_answer'], 'The database contains 3 employees.')
    
    def test_invalid_table_name_error_handling(self):
        """Test 8: Error Recovery - Invalid table names handled gracefully."""
        registry = ToolRegistry(self.test_db)
        
        result = registry.call_tool('describe_table', table_name='nonexistent_table')
        
        self.assertIn('Error:', result)
        self.assertIn('does not exist', result)
        self.assertIn('list_tables', result)  # Should suggest using list_tables
    
    @patch('google.generativeai.GenerativeModel')
    def test_agent_initialization(self, mock_genai_model):
        """Test 9: Agent initializes with all components."""
        # Mock the Gemini model
        mock_model_instance = Mock()
        mock_genai_model.return_value = mock_model_instance
        
        with patch('google.generativeai.configure'):
            agent = SQLAgent(
                gemini_api_key=self.mock_api_key,
                db_path=self.test_db,
                max_steps=5
            )
        
        # Check that agent has all required components
        self.assertIsNotNone(agent.tools)
        self.assertIsNotNone(agent.prompt_template)
        self.assertIsNotNone(agent.parser)
        self.assertEqual(agent.max_steps, 5)
        self.assertEqual(agent.db_path, self.test_db)


def run_tests():
    """Run all unit tests and display results."""
    print("🧪 Running SQL Agent Unit Tests...")
    print("=" * 60)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestSQLAgent)
    
    # Run tests with verbose output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n" + "=" * 60)
    if result.wasSuccessful():
        print("✅ All tests passed!")
        print(f"✅ Ran {result.testsRun} tests successfully")
    else:
        print(f"❌ {len(result.failures)} test(s) failed")
        print(f"❌ {len(result.errors)} test(s) had errors")
        
        if result.failures:
            print("\nFailures:")
            for test, traceback in result.failures:
                print(f"  - {test}: {traceback}")
        
        if result.errors:
            print("\nErrors:")
            for test, traceback in result.errors:
                print(f"  - {test}: {traceback}")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    exit(0 if success else 1)