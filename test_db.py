import sqlite3

# Test the database
conn = sqlite3.connect('sample_company.db')
cursor = conn.cursor()

# Check tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
print("Tables found:", tables)

# Check if we need to create data
if not tables:
    print("No tables found. Database might be empty.")
else:
    for table in tables:
        table_name = table[0]
        cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
        count = cursor.fetchone()[0]
        print(f"Table '{table_name}' has {count} rows")

conn.close()