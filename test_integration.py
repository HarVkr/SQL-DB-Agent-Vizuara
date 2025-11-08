"""
Integration tests for SQL Database Agent with the actual blade_corp.db database.
Tests the complete agent workflow with real data.
"""

import unittest
import os
from dotenv import load_dotenv
from agent import SQLAgent

class TestSQLAgentIntegration(unittest.TestCase):
    """Integration tests using the actual blade_corp.db database."""
    
    @classmethod
    def setUpClass(cls):
        """Set up integration tests with real database."""
        load_dotenv()
        
        # Check if blade_corp.db exists
        if not os.path.exists("blade_corp.db"):
            raise FileNotFoundError("blade_corp.db not found. Run db_create.py first.")
        
        # Check API key
        cls.api_key = os.getenv("GEMINI_API_KEY")
        if not cls.api_key:
            raise ValueError("GEMINI_API_KEY not found. Set up your API key.")
        
        print("🔧 Setting up integration tests with blade_corp.db...")
    
    def setUp(self):
        """Initialize agent for each test."""
        self.agent = SQLAgent(
            gemini_api_key=self.api_key,
            db_path="blade_corp.db",
            max_steps=6
        )
    
    def test_blade_corp_database_structure(self):
        """Test 1: Verify blade_corp.db has expected structure."""
        # Test that we can list tables
        result = self.agent.tools.call_tool('list_tables')
        
        # blade_corp.db should have employees, departments, projects tables
        expected_tables = ['employees', 'departments', 'projects']
        for table in expected_tables:
            self.assertIn(table, result, f"Table {table} not found in blade_corp.db")
    
    def test_employees_table_content(self):
        """Test 2: Verify employees table has expected content."""
        # Check employees table structure
        result = self.agent.tools.call_tool('describe_table', table_name='employees')
        
        self.assertIn('name: TEXT', result)
        self.assertIn('department: TEXT', result) 
        self.assertIn('salary: REAL', result)
        self.assertIn('Total rows:', result)  # Should have multiple rows
    
    def test_engineering_department_count(self):
        """Test 3: Count employees in Engineering department (real data)."""
        result = self.agent.tools.call_tool(
            'query_database', 
            query="SELECT COUNT(*) as count FROM employees WHERE department = 'Engineering'"
        )
        
        # Should find some engineering employees
        self.assertIn('count', result)
        self.assertNotIn('Error:', result)
    
    def test_salary_analysis(self):
        """Test 4: Test salary analysis queries on real data."""
        # Test average salary calculation
        avg_result = self.agent.tools.call_tool(
            'query_database',
            query="SELECT AVG(salary) as avg_salary FROM employees"
        )
        
        self.assertIn('avg_salary', avg_result)
        self.assertNotIn('Error:', avg_result)
        
        # Test highest salary
        max_result = self.agent.tools.call_tool(
            'query_database', 
            query="SELECT MAX(salary) as max_salary, name FROM employees"
        )
        
        self.assertIn('max_salary', max_result)
        self.assertNotIn('Error:', max_result)
    
    def test_complete_agent_workflow(self):
        """Test 5: Test complete agent workflow with real question."""
        question = "How many employees are in each department?"
        
        try:
            answer = self.agent.run(question)
            
            # Answer should be a string and not empty
            self.assertIsInstance(answer, str)
            self.assertTrue(len(answer) > 10)  # Should be a substantial answer
            self.assertNotIn('Error:', answer)
            
        except Exception as e:
            self.fail(f"Agent workflow failed: {e}")


def run_integration_tests():
    """Run integration tests with blade_corp.db."""
    print("🧪 Running SQL Agent Integration Tests with blade_corp.db...")
    print("=" * 70)
    
    try:
        # Create test suite
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromTestCase(TestSQLAgentIntegration)
        
        # Run tests with verbose output
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        print("\n" + "=" * 70)
        if result.wasSuccessful():
            print("✅ All integration tests passed!")
            print(f"✅ Tested with real blade_corp.db data")
        else:
            print(f"❌ {len(result.failures)} test(s) failed")
            print(f"❌ {len(result.errors)} test(s) had errors")
        
        return result.wasSuccessful()
        
    except Exception as e:
        print(f"❌ Integration tests failed to run: {e}")
        return False


if __name__ == '__main__':
    success = run_integration_tests()
    exit(0 if success else 1)