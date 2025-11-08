import sqlite3
import json
import re
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional


class Tool(ABC):
    """Base class for all tools that the agent can use."""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
    
    @abstractmethod
    def call(self, **kwargs) -> str:
        """Execute the tool with given parameters."""
        pass
    
    @abstractmethod
    def get_parameters(self) -> Dict[str, str]:
        """Get parameter specifications for this tool."""
        pass
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert tool to dictionary for LLM prompt."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.get_parameters()
        }


class ListTablesTool(Tool):
    """Tool to list all tables in the database."""
    
    def __init__(self, db_path: str):
        super().__init__(
            name="list_tables",
            description="Lists all tables in the database. Use this to explore the database structure."
        )
        self.db_path = db_path
    
    def call(self, **kwargs) -> str:
        """List all tables in the database."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            conn.close()
            
            if not tables:
                return "No tables found in the database."
            
            table_names = [table[0] for table in tables]
            return f"Tables in database: {', '.join(table_names)}"
            
        except sqlite3.Error as e:
            return f"Database error: {str(e)}"
        except Exception as e:
            return f"Error listing tables: {str(e)}"
    
    def get_parameters(self) -> Dict[str, str]:
        return {}  # No parameters needed


class DescribeTableTool(Tool):
    """Tool to describe a table's schema and get row count."""
    
    def __init__(self, db_path: str):
        super().__init__(
            name="describe_table",
            description="Describes a table's schema (columns, types) and row count. Use this to understand table structure before querying."
        )
        self.db_path = db_path
    
    def call(self, table_name: str = None, **kwargs) -> str:
        """Describe table schema and get row count."""
        if not table_name:
            return "Error: table_name parameter is required"
        
        # Basic validation - only allow alphanumeric and underscore
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', table_name):
            return f"Error: Invalid table name '{table_name}'. Use only letters, numbers, and underscores."
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Check if table exists
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?;", (table_name,))
            if not cursor.fetchone():
                conn.close()
                return f"Error: Table '{table_name}' does not exist. Use list_tables to see available tables."
            
            # Get schema
            cursor.execute(f"PRAGMA table_info({table_name});")
            schema_info = cursor.fetchall()
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
            row_count = cursor.fetchone()[0]
            
            conn.close()
            
            # Format schema information
            schema_lines = []
            for col_info in schema_info:
                col_name, col_type, not_null, default, pk = col_info[1], col_info[2], col_info[3], col_info[4], col_info[5]
                pk_marker = " (PRIMARY KEY)" if pk else ""
                null_marker = " NOT NULL" if not_null else ""
                default_marker = f" DEFAULT {default}" if default else ""
                schema_lines.append(f"  {col_name}: {col_type}{pk_marker}{null_marker}{default_marker}")
            
            result = f"Table '{table_name}' schema:\n" + "\n".join(schema_lines) + f"\nTotal rows: {row_count}"
            return result
            
        except sqlite3.Error as e:
            return f"Database error: {str(e)}"
        except Exception as e:
            return f"Error describing table: {str(e)}"
    
    def get_parameters(self) -> Dict[str, str]:
        return {"table_name": "Name of the table to describe (required)"}


class QueryDatabaseTool(Tool):
    """Tool to execute SELECT queries on the database."""
    
    def __init__(self, db_path: str, max_rows: int = 100):
        super().__init__(
            name="query_database",
            description="Executes a SELECT query on the database. Only SELECT statements are allowed. Results are limited to preserve readability."
        )
        self.db_path = db_path
        self.max_rows = max_rows
        self._valid_tables = None
        self._valid_columns = {}
    
    def _load_schema_info(self):
        """Load valid tables and columns for validation."""
        if self._valid_tables is not None:
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get all tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            self._valid_tables = set(row[0] for row in cursor.fetchall())
            
            # Get columns for each table
            for table in self._valid_tables:
                cursor.execute(f"PRAGMA table_info({table});")
                self._valid_columns[table] = set(row[1] for row in cursor.fetchall())
            
            conn.close()
        except Exception:
            self._valid_tables = set()
            self._valid_columns = {}
    
    def _validate_sql_query(self, query: str) -> str:
        """Validate that the query is safe and SELECT-only."""
        # Remove extra whitespace and convert to lowercase for checking
        clean_query = re.sub(r'\s+', ' ', query.strip().lower())
        
        # Must start with SELECT
        if not clean_query.startswith('select'):
            return "Error: Only SELECT queries are allowed. No INSERT, UPDATE, DELETE, DROP, or ALTER statements."
        
        # Check for dangerous keywords
        dangerous_keywords = [
            'insert', 'update', 'delete', 'drop', 'alter', 'create', 
            'truncate', 'replace', 'pragma', 'attach', 'detach'
        ]
        
        for keyword in dangerous_keywords:
            if re.search(r'\b' + keyword + r'\b', clean_query):
                return f"Error: '{keyword.upper()}' statements are not allowed. Only SELECT queries permitted."
        
        # Auto-add LIMIT if not present and query might return many rows
        if 'limit' not in clean_query and self.max_rows:
            query = query.rstrip('; ') + f' LIMIT {self.max_rows}'
        
        return query
    
    def call(self, query: str = None, **kwargs) -> str:
        """Execute a SELECT query on the database."""
        if not query:
            return "Error: query parameter is required"
        
        # Validate the query
        validated_query = self._validate_sql_query(query)
        if validated_query.startswith("Error:"):
            return validated_query
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute(validated_query)
            results = cursor.fetchall()
            column_names = [description[0] for description in cursor.description]
            
            conn.close()
            
            if not results:
                return "Query executed successfully but returned no results."
            
            # Format results as a table
            return self._format_results(column_names, results)
            
        except sqlite3.Error as e:
            return f"SQL Error: {str(e)}. Check your query syntax and table/column names."
        except Exception as e:
            return f"Error executing query: {str(e)}"
    
    def _format_results(self, columns: List[str], rows: List[tuple]) -> str:
        """Format query results as a readable table."""
        if not rows:
            return "No results found."
        
        # Calculate column widths
        col_widths = [len(col) for col in columns]
        for row in rows:
            for i, cell in enumerate(row):
                cell_str = str(cell) if cell is not None else "NULL"
                col_widths[i] = max(col_widths[i], len(cell_str))
        
        # Create header
        header = " | ".join(col.ljust(col_widths[i]) for i, col in enumerate(columns))
        separator = "-+-".join("-" * width for width in col_widths)
        
        # Create rows
        result_lines = [header, separator]
        for row in rows:
            formatted_row = " | ".join(
                str(cell).ljust(col_widths[i]) if cell is not None else "NULL".ljust(col_widths[i])
                for i, cell in enumerate(row)
            )
            result_lines.append(formatted_row)
        
        result = "\n".join(result_lines)
        
        if len(rows) >= self.max_rows:
            result += f"\n\n(Results limited to {self.max_rows} rows)"
        
        return result
    
    def get_parameters(self) -> Dict[str, str]:
        return {"query": "SELECT SQL query to execute (required)"}


class ToolRegistry:
    """Registry to manage and access all available tools."""
    
    def __init__(self, db_path: str, max_query_rows: int = 100):
        self.tools = {}
        self.db_path = db_path
        
        # Initialize all tools
        self.register_tool(ListTablesTool(db_path))
        self.register_tool(DescribeTableTool(db_path))
        self.register_tool(QueryDatabaseTool(db_path, max_query_rows))
    
    def register_tool(self, tool: Tool):
        """Register a tool in the registry."""
        self.tools[tool.name] = tool
    
    def get_tool(self, name: str) -> Optional[Tool]:
        """Get a tool by name."""
        return self.tools.get(name)
    
    def get_tool_descriptions(self) -> str:
        """Get formatted descriptions of all tools for the LLM prompt."""
        descriptions = []
        for tool in self.tools.values():
            desc = f"{tool.name}: {tool.description}"
            params = tool.get_parameters()
            if params:
                param_str = ", ".join(f"{k}: {v}" for k, v in params.items())
                desc += f" Parameters: {param_str}"
            descriptions.append(desc)
        
        return "\n".join(descriptions)
    
    def get_tool_names(self) -> List[str]:
        """Get list of all tool names."""
        return list(self.tools.keys())
    
    def call_tool(self, name: str, **kwargs) -> str:
        """Call a tool by name with given parameters."""
        tool = self.get_tool(name)
        if not tool:
            return f"Error: Tool '{name}' not found. Available tools: {', '.join(self.get_tool_names())}"
        
        try:
            return tool.call(**kwargs)
        except Exception as e:
            return f"Error calling tool '{name}': {str(e)}"


# Test the tools if run directly
if __name__ == "__main__":
    # Test with the sample database
    registry = ToolRegistry("blade_corp.db")
    
    print("=== Testing Tools ===")
    
    # Test list_tables
    print("\n1. List Tables:")
    print(registry.call_tool("list_tables"))
    
    # Test describe_table
    print("\n2. Describe Table:")
    print(registry.call_tool("describe_table", table_name="employees"))
    
    # Test query_database
    print("\n3. Query Database:")
    print(registry.call_tool("query_database", query="SELECT name, department, salary FROM employees WHERE salary > 70000"))
    
    # Test tool descriptions
    print("\n4. Tool Descriptions:")
    print(registry.get_tool_descriptions())