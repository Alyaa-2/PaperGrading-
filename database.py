import sqlite3
import os

DB_PATH = "data/app.db"

def get_connection():
    """Returns a connection to the SQLite database with row factory enabled."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Allows accessing columns by name
    return conn

def init_db():
    """Initializes the database schema for users and evaluation records."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Users table for secure authentication
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)
    
    # Evaluation results table for storing past grading records
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS evaluation_results (
            result_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            student_identifier TEXT,
            exam_title TEXT,
            rubric_title TEXT,
            final_grade TEXT,
            evaluation_summary TEXT,
            graded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    
    conn.commit()
    conn.close()

def search_results(user_id: int, user_role: str, username: str, query: str):
    """Searches past evaluation records securely based on user role and query keyword."""
    conn = get_connection()
    cursor = conn.cursor()
    
    search_term = f"%{query}%"
    
    if user_role == "Student":
        cursor.execute("""
            SELECT * FROM evaluation_results 
            WHERE student_identifier LIKE ? OR exam_title LIKE ? OR rubric_title LIKE ? OR final_grade LIKE ?
            ORDER BY graded_at DESC
        """, (search_term, search_term, search_term, search_term))
    else:
        cursor.execute("""
            SELECT * FROM evaluation_results 
            WHERE user_id = ? AND (student_identifier LIKE ? OR exam_title LIKE ? OR rubric_title LIKE ? OR final_grade LIKE ?)
            ORDER BY graded_at DESC
        """, (user_id, search_term, search_term, search_term, search_term))
    
    rows = cursor.fetchall()
    conn.close()
    return rows

def save_evaluation_result(user_id: int, student_id: str, exam_title: str, rubric_title: str, final_grade: str, summary: str):
    """Saves a new AI grading evaluation record into the database."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO evaluation_results (user_id, student_identifier, exam_title, rubric_title, final_grade, evaluation_summary)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (user_id, student_id, exam_title, rubric_title, final_grade, summary))
    
    conn.commit()
    conn.close()

def get_all_users():
    """Retrieves all registered users for admin management."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, full_name, role FROM users ORDER BY id ASC")
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_user_by_id(user_id: int):
    """Deletes a user account by their ID (Admin privilege)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()