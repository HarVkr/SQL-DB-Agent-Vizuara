import sqlite3

def create_sample_database():
    # Create/connect to database
    conn = sqlite3.connect('blade_corp.db')
    cursor = conn.cursor()
    
    # Create employees table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS employees (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        department TEXT NOT NULL,
        salary REAL,
        hire_date DATE,
        manager_id INTEGER
    )
    ''')
    
    # Create departments table  
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS departments (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        budget REAL,
        location TEXT
    )
    ''')
    
    # Create projects table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        department_id INTEGER,
        start_date DATE,
        end_date DATE,
        status TEXT,
        FOREIGN KEY (department_id) REFERENCES departments (id)
    )
    ''')
    
    # Insert sample data
    employees_data = [
        (1, 'Alice Johnson', 'Engineering', 95000, '2022-01-15', None),
        (2, 'Bob Smith', 'Engineering', 85000, '2022-03-20', 1),
        (3, 'Carol Williams', 'Marketing', 70000, '2021-11-10', None),
        (4, 'David Brown', 'Marketing', 65000, '2023-02-01', 3),
        (5, 'Eve Davis', 'Sales', 80000, '2022-06-30', None),
        (6, 'Frank Miller', 'Sales', 75000, '2023-01-15', 5),
        (7, 'Grace Wilson', 'Engineering', 90000, '2021-09-25', 1),
        (8, 'Hank Moore', 'Marketing', 72000, '2022-12-05', 3),
        (9, 'Ivy Taylor', 'Sales', 78000, '2023-03-10', 5),
        (10, 'Jack Anderson', 'Engineering', 88000, '2022-07-22', 1),
        (11, 'Kathy Thomas', 'Marketing', 69000, '2021-10-30', 3),
        (12, 'Leo Jackson', 'Sales', 76000, '2022-11-15', 5),
        (13, 'Mia White', 'Engineering', 92000, '2023-04-01', 1),
        (14, 'Nina Harris', 'Marketing', 71000, '2022-08-18', 3),
        (15, 'Oscar Martin', 'Sales', 77000, '2021-12-20', 5),
        (16, 'Paul Thompson', 'Engineering', 86000, '2022-05-14', 1),
        (17, 'Quinn Garcia', 'Marketing', 68000, '2023-01-25', 3),
        (18, 'Rita Martinez', 'Sales', 79000, '2022-09-30', 5),
        (19, 'Sam Robinson', 'Engineering', 94000, '2021-11-05', 1),
        (20, 'Tina Clark', 'Marketing', 73000, '2022-04-12', 3),
    ]
    
    departments_data = [
        (1, 'Engineering', 500000, 'Building A'),
        (2, 'Marketing', 200000, 'Building B'), 
        (3, 'Sales', 300000, 'Building C'),
        (4, 'HR', 150000, 'Building D'),
        (5, 'Finance', 250000, 'Building E'),
        (6, 'IT', 400000, 'Building F'),
    ]
    
    projects_data = [
        (1, 'Website Redesign', 1, '2023-01-01', '2023-06-30', 'In Progress'),
        (2, 'Mobile App', 1, '2023-03-01', '2023-12-31', 'Planning'),
        (3, 'Q4 Campaign', 2, '2023-10-01', '2023-12-31', 'Active'),
        (4, 'Lead Generation', 3, '2023-02-01', '2023-05-31', 'Completed'),
        (5, 'Employee Onboarding', 4, '2023-04-01', '2023-09-30', 'In Progress'),
        (6, 'Budget Analysis', 5, '2023-05-01', '2023-11-30', 'Planning'),
        (7, 'Cloud Migration', 1, '2023-06-01', '2024-01-31', 'Planning'),
        (8, 'Social Media Strategy', 2, '2023-07-01', '2023-10-31', 'Active'),
        (9, 'Sales Training', 3, '2023-08-01', '2023-12-31', 'Planned'),
        (10, 'IT Infrastructure Upgrade', 6, '2023-09-01', '2024-03-31', 'In Progress'),
    ]
    
    cursor.executemany('INSERT OR REPLACE INTO employees VALUES (?,?,?,?,?,?)', employees_data)
    cursor.executemany('INSERT OR REPLACE INTO departments VALUES (?,?,?,?)', departments_data)  
    cursor.executemany('INSERT OR REPLACE INTO projects VALUES (?,?,?,?,?,?)', projects_data)
    
    conn.commit()
    conn.close()
    print("Sample database 'blade_corp.db' created successfully!")

if __name__ == "__main__":
    create_sample_database()