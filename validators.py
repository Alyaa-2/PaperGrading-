import os
import re

# Configuration constants
ALLOWED_EXAM_TYPES = ["pdf", "txt", "docx"]
ALLOWED_RUBRIC_TYPES = ["pdf"]
MAX_FILE_SIZE_MB = 200

def validate_registration(username: str, password: str, full_name: str, role: str) -> tuple[bool, str]:
    """
    Validates user registration details with balanced security rules:
    - Username safety checks (alphanumeric, dots, hyphens, underscores)
    - Strong & simple password policy (min 8 chars, requires letters & numbers)
    - Input bounds and empty field checks
    """
    if not username or not username.strip():
        return False, "Username cannot be empty."
    if not password or not password.strip():
        return False, "Password cannot be empty."
    if not full_name or not full_name.strip():
        return False, "Full name cannot be empty."
    if not role or not role.strip():
        return False, "Please select a valid role."
        
    clean_user = username.strip()
    
    # Prevent injection or malformed character attempts in usernames
    if not re.match(r"^[\w\.-]+$", clean_user):
        return False, "Username can only contain letters, numbers, dots, hyphens, and underscores."
        
    if len(clean_user) < 3 or len(clean_user) > 50:
        return False, "Username must be between 3 and 50 characters long."
        
    # --- Strong & Simple Password Policy ---
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password) > 128:
        return False, "Password is too long (maximum 128 characters)."
    
    # Must contain at least one letter and one number (easy to type, prevents weak passwords like '12345678')
    if not re.search(r"[A-Za-z]", password) or not re.search(r"[0-9]", password):
        return False, "Password must contain a mix of letters and numbers."
        
    return True, "Valid"

def validate_login(username: str, password: str) -> tuple[bool, str]:
    """
    Validates login credentials to defend against empty entries, 
    malformed inputs, and denial-of-service payload flooding.
    """
    if not username or not username.strip():
        return False, "Username cannot be empty."
    if not password or not password.strip():
        return False, "Password cannot be empty."
        
    # Enforce strict maximum length boundaries to mitigate buffer/payload attacks
    if len(username) > 100 or len(password) > 128:
        return False, "Invalid input length."
        
    return True, "Valid"

def validate_exam_file(uploaded_file) -> tuple[bool, str]:
    """Validates uploaded student answer papers."""
    if uploaded_file is None:
        return False, "No student papers found. Please upload answer sheets."
    if uploaded_file.size == 0:
        return False, "Uploaded student paper is empty."
    if uploaded_file.size > MAX_FILE_SIZE_MB * 1024 * 1024:
        return False, f"File size exceeds the {MAX_FILE_SIZE_MB}MB limit."
        
    ext = uploaded_file.name.split(".")[-1].lower()
    if ext not in ALLOWED_EXAM_TYPES:
        return False, f"Unsupported format (.{ext}). Please upload PDF, TXT, or DOCX."
        
    return True, "Valid"

def validate_rubric_file(uploaded_file) -> tuple[bool, str]:
    """Validates uploaded grading rubrics."""
    if uploaded_file is None:
        return False, "No rubric files uploaded. Please upload rubrics."
    if uploaded_file.size == 0:
        return False, "Uploaded rubric file is empty."
    if uploaded_file.size > MAX_FILE_SIZE_MB * 1024 * 1024:
        return False, f"Rubric file size exceeds the {MAX_FILE_SIZE_MB}MB limit."
        
    ext = uploaded_file.name.split(".")[-1].lower()
    if ext not in ALLOWED_RUBRIC_TYPES:
        return False, "Please upload a valid rubric PDF."
        
    return True, "Valid"