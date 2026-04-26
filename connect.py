import psycopg2
import os
import sys
from config import DB_CONFIG

# Устанавливаем кодировку для обхода проблемы с кириллицей
os.environ['PGCLIENTENCODING'] = 'UTF8'

def get_db_connection():
    """Create and return a database connection"""
    try:
        # Используем connection string вместо параметров
        conn_string = f"dbname={DB_CONFIG['dbname']} user={DB_CONFIG['user']} password={DB_CONFIG['password']} host={DB_CONFIG['host']} port={DB_CONFIG['port']} client_encoding=UTF8"
        conn = psycopg2.connect(conn_string)
        return conn
    except psycopg2.Error as e:
        print(f"Database connection error: {e}")
        return None

def init_database():
    """Initialize the database with schema and procedures"""
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        cursor = conn.cursor()
        
        # Execute schema.sql
        with open('schema.sql', 'r', encoding='utf-8') as f:
            schema_sql = f.read()
            cursor.execute(schema_sql)
        
        # Execute procedures.sql
        with open('procedures.sql', 'r', encoding='utf-8') as f:
            procedures_sql = f.read()
            cursor.execute(procedures_sql)
        
        conn.commit()
        print("✅ Database initialized successfully!")
        return True
        
    except psycopg2.Error as e:
        print(f"Error initializing database: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

def create_test_data():
    """Create test data"""
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        cursor = conn.cursor()
        
        # Check if contacts exist
        cursor.execute("SELECT COUNT(*) FROM contacts")
        count = cursor.fetchone()[0]
        
        if count == 0:
            # Insert test contacts
            test_contacts = [
                ('John Doe', 'john@gmail.com', '1990-05-15', 'Work'),
                ('Jane Smith', 'jane@yahoo.com', '1988-08-22', 'Friend'),
                ('Bob Johnson', 'bob@hotmail.com', '1995-03-10', 'Family'),
                ('Alice Brown', 'alice@gmail.com', '1992-11-30', 'Other'),
            ]
            
            for contact in test_contacts:
                cursor.execute("""
                    INSERT INTO contacts (name, email, birthday, group_id)
                    VALUES (%s, %s, %s, (SELECT id FROM groups WHERE name = %s))
                    ON CONFLICT (name) DO NOTHING
                    RETURNING id
                """, contact)
                
                contact_id = cursor.fetchone()
                if contact_id:
                    contact_id = contact_id[0]
                    # Add phones
                    phones = [
                        ('+1234567890', 'mobile'),
                        ('+0987654321', 'home'),
                    ]
                    for phone, ptype in phones:
                        cursor.execute("""
                            INSERT INTO phones (contact_id, phone, type)
                            VALUES (%s, %s, %s)
                            ON CONFLICT (contact_id, phone) DO NOTHING
                        """, (contact_id, phone, ptype))
            
            conn.commit()
            print("✅ Test data created successfully!")
        
    except Exception as e:
        print(f"Error creating test data: {e}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()