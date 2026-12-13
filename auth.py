import sqlite3
import bcrypt
import database as db
from validators import validate_registration, validate_login

def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def verify_password(password: str, hashed_password: str) -> bool:
    """Verify a password against a bcrypt hash."""
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))

def register_user(full_name: str, username: str, password: str, role: str) -> tuple[bool, str]:
    """Registers a new user after validation."""
    # 1. Validate inputs using validators.py
    is_valid, msg = validate_registration(username, password, full_name, role)
    if not is_valid:
        return False, msg
    
    conn = db.get_connection()
    cursor = conn.cursor()
    
    try:
        # Check if username already exists
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cursor.fetchone():
            return False, "Username already exists. Please choose another."
        
        # Hash password and insert user
        hashed_pw = hash_password(password)
        cursor.execute(
            "INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
            (username, hashed_pw, full_name, role)
        )
        conn.commit()
        return True, "Registration successful! Please login."
    except Exception as e:
        return False, f"Database error during registration: {e}"
    finally:
        conn.close()

def authenticate_user(username: str, password: str) -> dict | None:
    """Authenticates a user and returns their info dictionary if successful."""
    is_valid, _ = validate_login(username, password)
    if not is_valid:
        return None
        
    conn = db.get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT id, username, password_hash, full_name, role FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        
        if user and verify_password(password, user["password_hash"]):
            return {
                "id": user["id"],
                "username": user["username"],
                "full_name": user["full_name"],
                "role": user["role"]
            }
        return None
    except Exception as e:
        print(f"Authentication error: {e}")
        return None
    finally:
        conn.close()