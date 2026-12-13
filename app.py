import streamlit as st
import os
from dotenv import load_dotenv

load_dotenv()

import auth
import database as db
import validators
import pdf_utils
import gemini_grader

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="AI Paper Grading & Evaluation System",
    page_icon="📝",
    layout="wide"
)

st.markdown("""
<style>
    /* Modern Dashboard Container Cards */
    .stMainBlockContainer {
        background-color: transparent;
    }
    
    /* Custom Evaluation Button Style */
    div.stButton > button:first-child {
        background: linear-gradient(135deg, #4F46E5 0%, #3B82F6 100%);
        color: white;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.6rem 1.2rem;
        border: none;
        box-shadow: 0 4px 12px rgba(79, 70, 229, 0.3);
        transition: all 0.3s ease;
        width: 100%;
    }
    div.stButton > button:first-child:hover {
        background: linear-gradient(135deg, #4338CA 0%, #2563EB 100%);
        box-shadow: 0 6px 16px rgba(79, 70, 229, 0.4);
        transform: translateY(-1px);
    }

    /* Dashboard Metric Cards Refinement */
    [data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.08);
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
    /* Improve block container spacing */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    /* Style file upload boxes and containers */
    div.stFileUploader {
        padding: 10px;
        border-radius: 8px;
        border: 1px dashed rgba(250, 250, 250, 0.2);
    }
    /* Polish metric cards */
    [data-testid="stMetricValue"] {
        font-size: 1.8rem;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# --- INITIALIZE DATABASE ---
try:
    db.init_db()
except Exception as e:
    st.error(f"Database initialization error: {e}")

# --- AUTHENTICATION STATE GATE ---
if "user" not in st.session_state:
    st.title("📝 AI Paper Grading System")
    st.markdown("Please log in or create an account to access the platform.")
    
    tab_login, tab_register = st.tabs(["Login", "Register"])
    
    # --- LOGIN TAB ---
    with tab_login:
        st.subheader("Sign In")
        login_user = st.text_input("Username", key="login_user")
        login_pass = st.text_input("Password", type="password", key="login_pass")
        
        if st.button("Login"):
            user = auth.authenticate_user(login_user, login_pass)
            if user:
                st.session_state["user"] = user
                st.success(f"Welcome back, {user['full_name']}!")
                st.rerun()
            else:
                st.error("Invalid username or password.")
                
    # --- REGISTER TAB ---
    with tab_register:
        st.subheader("Create Account")
        reg_full_name = st.text_input("Full Name", key="reg_fullname")
        reg_user = st.text_input("Choose Username", key="reg_user")
        reg_pass = st.text_input("Choose Password", type="password", key="reg_pass")
        reg_confirm_pass = st.text_input("Confirm Password", type="password", key="reg_confirm")
        reg_role = st.selectbox("Select Role", ["Teacher", "Student", "Admin"], key="reg_role")
        
        if st.button("Create Account"):
            success, msg = auth.register_user(
                reg_full_name, 
                reg_user, 
                reg_pass, 
                reg_role
            )
            
            if success:
                st.success(msg)
            else:
                st.error(msg)

else:
    # --- MAIN AUTHENTICATED DASHBOARD ---
    user_info = st.session_state["user"]
    user_role = user_info.get("role", "Student")
    
    # Sidebar Navigation & User Info
    st.sidebar.title("Navigation")
    st.sidebar.success(f"**Account:** {user_info.get('username', user_info.get('full_name'))}\n**Role:** {user_role}")
    
    if st.sidebar.button("Logout"):
        del st.session_state["user"]
        st.rerun()
        
    # Dynamically build allowed navigation options based on RBAC role
    if user_role == "Teacher":
        nav_options = ["Dashboard", "Search Evaluations", "Upload & Grade"]
    elif user_role == "Admin":
        nav_options = ["Dashboard", "Search Evaluations", "Admin Panel"]
    else:
        # Students get a dedicated, clear view for grades and feedback
        nav_options = ["Dashboard", "My Grades & Feedback"]
        
    app_mode = st.sidebar.radio("Go to", nav_options)

    # --- DASHBOARD VIEW ---
    if app_mode == "Dashboard":
        st.title(f"Welcome to your Dashboard, {user_info['full_name']}")
        st.markdown("Use the sidebar to navigate between available workflows and records.")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("User Role", user_role)
        with col2:
            st.metric("System Status", "Secure & Active")
        with col3:
            st.metric("Database", "SQLite (Encrypted)")

    # --- SEARCH EVALUATIONS / MY GRADES VIEW ---
    elif app_mode in ["Search Evaluations", "My Grades & Feedback"]:
        if user_role == "Student":
            st.title("📊 My Final Grades & Feedback")
            st.markdown("View your graded assignments, final scores, and professor feedback.")
            search_prompt = "Search by Exam Title or Keyword (leave blank or type your name to see all):"
        else:
            st.title("🔍 Search Past Evaluations")
            st.markdown("Filter through saved grading evaluations by Student ID, Grade, or Result Record ID.")
            search_prompt = "Enter Student Name / ID or Keyword to Search:"

        search_query = st.text_input(search_prompt, placeholder="e.g., Midterm or History")
        
        if user_role == "Student" or search_query:
            try:
                results = db.search_results(user_info["id"], user_role, user_info["username"], search_query if search_query else "")
                
                if results:
                    st.success(f"Found {len(results)} evaluation record(s).")
                    for res in results:
                        if user_role == "Student" and user_info["username"].lower() not in res['student_identifier'].lower() and user_info["full_name"].lower() not in res['student_identifier'].lower():
                            continue

                        with st.expander(f"Exam: {res['exam_title']} | Final Grade: {res['final_grade']} | Graded: {res['graded_at']}"):
                            st.write(f"**Student Identifier:** {res['student_identifier']}")
                            st.write(f"**Rubric Used:** {res['rubric_title']}")
                            st.markdown("### 📝 Evaluation Feedback & Summary")
                            st.info(res['evaluation_summary'])
                else:
                    if user_role == "Student":
                        st.info("No grades or feedback available yet.")
                    else:
                        st.warning("No matching evaluations found.")
            except Exception as e:
                st.error(f"Search error: {e}")

    # --- ADMIN PANEL VIEW ---
    elif app_mode == "Admin Panel":
        if user_role != "Admin":
            st.error("Access Denied: Admin privileges required.")
            st.stop()

        st.title("🛡️ System & User Management Panel")
        st.markdown("Manage registered platform users, review roles, and oversee system configurations.")

        st.subheader("👥 Registered Platform Users")
        try:
            users = db.get_all_users()
            if users:
                for u in users:
                    with st.container(border=True):
                        col_u1, col_u2, col_u3, col_u4 = st.columns([2, 2, 2, 1])
                        with col_u1:
                            st.write(f"**Name:** {u['full_name']}")
                        with col_u2:
                            st.write(f"**Username:** `{u['username']}`")
                        with col_u3:
                            st.write(f"**Role:** `{u['role']}`")
                        with col_u4:
                            if u['username'] != user_info.get('username'):
                                if st.button("Delete", key=f"del_user_{u['id']}"):
                                    db.delete_user_by_id(u['id'])
                                    st.success(f"User {u['username']} deleted.")
                                    st.rerun()
                            else:
                                st.caption("Current User")
            else:
                st.info("No registered users found.")
        except Exception as e:
            st.error(f"Error loading users: {e}")

    # --- UPLOAD & GRADE VIEW (TEACHER ONLY) ---
    elif app_mode == "Upload & Grade":
        if user_role != "Teacher":
            st.error("Access Denied: Only Teachers have permission to access the paper grading and upload module.")
            st.stop()

        st.title("📂 Upload Papers & AI Grading")
        st.markdown("Upload student assessment files and grading rubrics, evaluate with Gemini AI, and review/approve scores before final saving.")
        
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            student_id = st.text_input("Student Identifier / Name", placeholder="e.g., STU-1024 or Jane Doe", key="grading_student_id")
        with col_m2:
            exam_title = st.text_input("Exam / Assignment Title", placeholder="e.g., Midterm Essay - History 101", key="grading_exam_title")
            
        uploaded_exam = st.file_uploader("Upload Student Paper", type=["pdf", "txt", "docx", "png", "jpg", "jpeg"], key="grading_exam_file")
        uploaded_rubric = st.file_uploader("Upload Grading Rubric", type=["pdf", "txt"], key="grading_rubric_file")
        
        # Initialize session state for pending review if not present
        if "pending_evaluation" not in st.session_state:
            st.session_state["pending_evaluation"] = None

        if st.button("Evaluate Paper with AI"):
            exam_valid, exam_msg = validators.validate_exam_file(uploaded_exam)
            rubric_valid, rubric_msg = validators.validate_rubric_file(uploaded_rubric)
            
            if not student_id.strip():
                st.error("Please enter a student identifier or name.")
            elif not exam_title.strip():
                st.error("Please enter an exam or assignment title.")
            elif not exam_valid:
                st.error(exam_msg)
            elif not rubric_valid:
                st.error(rubric_msg)
            else:
                with st.spinner("Analyzing paper with Gemini AI multimodal grader..."):
                    rubric_text = pdf_utils.extract_file_content(uploaded_rubric)
                    
                    if not rubric_text:
                        st.error("Could not extract any text from the rubric file.")
                    else:
                        final_grade, evaluation_summary = gemini_grader.evaluate_paper(uploaded_exam, rubric_text)
                        
                        if final_grade == "Error":
                            st.error(evaluation_summary)
                        else:
                            # Store in session state so teacher can review/modify before saving
                            st.session_state["pending_evaluation"] = {
                                "student_id": student_id.strip(),
                                "exam_title": exam_title.strip(),
                                "rubric_name": uploaded_rubric.name,
                                "grade": final_grade,
                                "summary": evaluation_summary
                            }
                            st.rerun()

        # --- REVIEW, MODIFY & APPROVE WORKFLOW ---
        if st.session_state["pending_evaluation"]:
            st.markdown("---")
            st.subheader("📝 Review & Modify AI Evaluation")
            st.info("Review the AI-generated assessment below. You can modify the final grade or feedback summary before officially approving and saving it to the student record.")
            
            pending = st.session_state["pending_evaluation"]
            
            with st.form(key="approval_form"):
                edited_grade = st.text_input("Modify Final Grade / Score", value=pending["grade"])
                edited_summary = st.text_area("Modify Evaluation Feedback & Summary", value=pending["summary"], height=250)
                
                col_btn1, col_btn2 = st.columns(2)
                with col_btn1:
                    approve_btn = st.form_submit_button("✅ Approve & Save to Database")
                with col_btn2:
                    discard_btn = st.form_submit_button("❌ Discard Evaluation")
                
                if approve_btn:
                    try:
                        db.save_evaluation_result(
                            user_id=user_info["id"],
                            student_id=pending["student_id"],
                            exam_title=pending["exam_title"],
                            rubric_title=pending["rubric_name"],
                            final_grade=edited_grade,
                            summary=edited_summary
                        )
                        st.success("Evaluation approved and successfully saved to the database!")
                        st.session_state["pending_evaluation"] = None
                        st.rerun()
                    except Exception as db_err:
                        st.error(f"Failed to save to database: {db_err}")
                        
                if discard_btn:
                    st.session_state["pending_evaluation"] = None
                    st.warning("Evaluation discarded.")
                    st.rerun()