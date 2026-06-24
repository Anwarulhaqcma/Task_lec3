import sqlite3
import streamlit as st
from google import genai
from google.genai import types

# ---------------------------------------------------------
# 1. DATABASE MANAGEMENT SETUP
# ---------------------------------------------------------
DB_FILE = "school_management.db"

def init_db():
    """Initializes the database tables and updates columns if missing."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # 1. Create the base table if it doesn't exist
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            grade TEXT NOT NULL,
            roll_no TEXT UNIQUE NOT NULL,
            status TEXT DEFAULT 'Active'
        )
    """)
    
    # 2. Expert Guard: Safely add performance_notes if it was missing from an older version
    try:
        cursor.execute("ALTER TABLE students ADD COLUMN performance_notes TEXT")
    except sqlite3.OperationalError:
        # If the column already exists, SQLite throws an error, which we safely ignore
        pass
        
    conn.commit()
    conn.close()

def get_all_students():
    """Fetches all student records to display in the UI data table."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT name, grade, roll_no, status, performance_notes FROM students")
    rows = cursor.fetchall()
    conn.close()
    return rows

def register_student(name, grade, roll_no, notes):
    """Saves a new student record entered via the UI Form."""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO students (name, grade, roll_no, performance_notes) VALUES (?, ?, ?, ?)",
            (name, grade, roll_no, notes)
        )
        conn.commit()
        conn.close()
        return True, f"Successfully registered {name}!"
    except sqlite3.IntegrityError:
        return False, f"Registration Error: Roll Number '{roll_no}' already exists."
    except Exception as e:
        return False, str(e)

# Run database setup automatically on bootup
init_db()

# ---------------------------------------------------------
# 2. INITIALIZE GEMINI API VIA STREAMLIT SECRETS
# ---------------------------------------------------------
try:
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
except Exception:
    st.error("API Configuration Missing: Please verify your .streamlit/secrets.toml file contains your GEMINI_API_KEY.")

# ---------------------------------------------------------
# 3. APPLICATION USER INTERFACE DESIGN
# ---------------------------------------------------------
st.set_page_config(page_title="School Management Hub", layout="wide")

st.title("🏫 School Management ERP Dashboard")
st.caption("Enterprise Administration Portal powered by Google Gemini AI Solutions")
st.markdown("---")

# Setup Navigation Tabs to separate modules visually
tab_dashboard, tab_registration, tab_ai_tools = st.tabs([
    "📊 Roster Dashboard", 
    "📝 Registration Desk", 
    "🤖 AI Smart Tools"
])

# ---------------------------------------------------------
# MODULE 1: ROSTER DASHBOARD (VIEW DATA)
# ---------------------------------------------------------
with tab_dashboard:
    st.subheader("Current Student Records Enrolled")
    st.markdown("This section lists all active student accounts in the local SQLite database matrix.")
    
    # Retrieve fresh database records
    records = get_all_students()
    
    if not records:
        st.info("No records found. Head over to the 'Registration Desk' tab to insert your first student account.")
    else:
        # Convert records into clean rows for display
        student_list = []
        for index, row in enumerate(records):
            student_list.append({
                "Serial": index + 1,
                "Student Name": row[0],
                "Assigned Grade / Class": row[1],
                "Roll Number Identifier": row[2],
                "System Status": row[3],
                "Academic Performance Notes": row[4] if row[4] else "No custom updates provided."
            })
        
        # Output data directly into an interactive desktop grid UI component
        st.dataframe(student_list, use_container_width=True, hide_index=True)

# ---------------------------------------------------------
# MODULE 2: REGISTRATION DESK (DATA ENTRY FORM)
# ---------------------------------------------------------
with tab_registration:
    st.subheader("New Student Enrollment Entry Form")
    st.markdown("Fill out the official registration credentials below to update the system database.")
    
    # Isolate data entry inside a structured form layout component
    with st.form("student_entry_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        
        with col1:
            input_name = st.text_input("Full Legal Name", placeholder="e.g. Ali Ahmed")
            input_roll = st.text_input("Unique Roll Number ID", placeholder="e.g. S-2026-041")
            
        with col2:
            input_grade = st.selectbox("Academic Grade / Placement Level", [
                "Grade 9", "Grade 10", "Grade 11", "Grade 12", "BS-Commerce", "Python Full Course"
            ])
            input_notes = st.text_area("Initial Performance / Background Notes", placeholder="Optional details regarding student tracking profile.")
            
        submit_button = st.form_submit_button("Complete Registration Execution")
        
        if submit_button:
            if not input_name.strip() or not input_roll.strip():
                st.error("Validation Failed: Both 'Full Legal Name' and 'Unique Roll Number ID' are required inputs.")
            else:
                success, response_msg = register_student(input_name, input_grade, input_roll, input_notes)
                if success:
                    st.success(response_msg)
                    # Force page rerun to update the dashboard view tab seamlessly
                    st.rerun()
                else:
                    st.error(response_msg)

# ---------------------------------------------------------
# MODULE 3: AI SMART TOOLS (INTELLIGENT ACTIONS)
# ---------------------------------------------------------
with tab_ai_tools:
    st.subheader("AI Administrative Automation Console")
    st.markdown("Leverage the Google Gemini API to analyze current data metrics and generate documentation instantly.")
    
    records = get_all_students()
    
    if not records:
        st.info("AI analytical systems require active database profiles. Register students first.")
    else:
        # Build a drop-down menu containing active student names directly from our database
        student_names = [row[0] for row in records]
        selected_student = st.selectbox("Select Target Student Record for AI Analysis:", student_names)
        
        # Pull matching data corresponding to selected name
        selected_data = next(item for item in records if item[0] == selected_student)
        
        st.markdown(f"**Target Selection Context Profile:** Grade: `{selected_data[1]}` | Roll ID: `{selected_data[2]}`")
        
        # Provide structural operations buttons instead of a text chat box
        st.markdown("### Choose an Automated AI Action:")
        col_btn1, col_btn2 = st.columns(2)
        
        ai_prompt_context = ""
        action_clicked = False
        
        with col_btn1:
            if st.button("📝 Draft Official Welcome Letter", use_container_width=True):
                action_clicked = True
                ai_prompt_context = (
                    f"Write a formal, highly encouraging welcome acceptance letter from the school principal "
                    f"to a student named {selected_data[0]} who just enrolled into {selected_data[1]} with "
                    f"Roll ID {selected_data[2]}."
                )
                
        with col_btn2:
            if st.button("📊 Generate Performance Warning Letter", use_container_width=True):
                action_clicked = True
                ai_prompt_context = (
                    f"Generate a professional, constructive academic performance report summary and parental advisory notification "
                    f"for the student {selected_data[0]} in {selected_data[1]}. Use these tracked behavioral background details "
                    f"to tailor the specific advice: '{selected_data[4]}'."
                )
                
        # Handle execution output cleanly inside a dedicated visual card if a button is triggered
        if action_clicked and ai_prompt_context:
            with st.spinner("AI Processing Engine executing data operations pipeline..."):
                try:
                    response = client.models.generate_content(
                        model='gemini-2.5-flash',
                        contents=ai_prompt_context
                    )
                    
                    st.markdown("---")
                    st.success("✨ AI Generated Automation Document Output:")
                    st.info(response.text)
                    
                except Exception as e:
                    st.error(f"AI System call failure occurred: {str(e)}")