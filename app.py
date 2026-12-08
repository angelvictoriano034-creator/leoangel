
import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime

st.set_page_config(
    page_title="Online Attendance Monitoring System",
    page_icon="📚",
    layout="wide"
)

conn = sqlite3.connect("attendance.db", check_same_thread=False)

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS students (
    student_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    course TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT,
    date TEXT,
    time TEXT,
    status TEXT
)
""")

conn.commit()

st.title("📚 Online Attendance Monitoring System")
st.caption("Student Attendance Management")

menu = st.sidebar.selectbox(
    "Navigation",
    [
        "Dashboard",
        "Add Student",
        "Student List",
        "Record Attendance",
        "Attendance Records"
    ]
)

# DASHBOARD
if menu == "Dashboard":

    st.header("Admin Dashboard")

    students = pd.read_sql_query(
        "SELECT * FROM students", conn
    )

    attendance = pd.read_sql_query(
        "SELECT * FROM attendance", conn
    )

    today = datetime.now().strftime("%Y-%m-%d")

    today_records = attendance[
        attendance["date"] == today
    ] if not attendance.empty else pd.DataFrame()

    total = len(students)
    present = len(today_records[
        today_records["status"] == "Present"
    ]) if not today_records.empty else 0

    late = len(today_records[
        today_records["status"] == "Late"
    ]) if not today_records.empty else 0

    absent = len(today_records[
        today_records["status"] == "Absent"
    ]) if not today_records.empty else 0

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Students", total)
    col2.metric("Present Today", present)
    col3.metric("Late Today", late)
    col4.metric("Absent Today", absent)

    st.subheader("Today's Attendance")

    if not today_records.empty:
        st.dataframe(today_records, use_container_width=True)
    else:
        st.info("No attendance records for today.")

# ADD STUDENT
elif menu == "Add Student":

    st.header("➕ Add New Student")

    with st.form("student_form"):

        student_id = st.text_input("Student ID")
        name = st.text_input("Full Name")
        course = st.text_input("Course / Section")

        submitted = st.form_submit_button("Save Student")

        if submitted:

            if student_id and name and course:

                try:
                    cursor.execute(
                        "INSERT INTO students VALUES (?, ?, ?)",
                        (student_id, name, course)
                    )

                    conn.commit()

                    st.success("Student added successfully!")

                except sqlite3.IntegrityError:
                    st.error("Student ID already exists!")

            else:
                st.warning("Please fill in all fields.")

# STUDENT LIST
elif menu == "Student List":

    st.header("👨‍🎓 Student List")

    students = pd.read_sql_query(
        "SELECT * FROM students", conn
    )

    search = st.text_input("Search student")

    if search:
        students = students[
            students.astype(str).apply(
                lambda row: row.str.contains(
                    search, case=False
                ).any(), axis=1
            )
        ]

    st.dataframe(students, use_container_width=True)

# RECORD ATTENDANCE
elif menu == "Record Attendance":

    st.header("📝 Record Student Attendance")

    students = pd.read_sql_query(
        "SELECT * FROM students", conn
    )

    if students.empty:
        st.warning("Please add students first.")

    else:

        student_options = {
            f"{row['student_id']} - {row['name']}":
            row['student_id']
            for _, row in students.iterrows()
        }

        with st.form("attendance_form"):

            selected = st.selectbox(
                "Select Student",
                list(student_options.keys())
            )

            status = st.selectbox(
                "Attendance Status",
                ["Present", "Late", "Absent"]
            )

            submitted = st.form_submit_button(
                "Submit Attendance"
            )

            if submitted:

                student_id = student_options[selected]

                today = datetime.now().strftime("%Y-%m-%d")
                current_time = datetime.now().strftime("%I:%M:%S %p")

                cursor.execute("""
                    SELECT id FROM attendance
                    WHERE student_id = ? AND date = ?
                """, (student_id, today))

                if cursor.fetchone():
                    st.warning(
                        "Attendance already recorded today!"
                    )

                else:
                    cursor.execute("""
                        INSERT INTO attendance
                        (student_id, date, time, status)
                        VALUES (?, ?, ?, ?)
                    """, (
                        student_id,
                        today,
                        current_time,
                        status
                    ))

                    conn.commit()

                    st.success("Attendance recorded successfully!")

# ATTENDANCE RECORDS
elif menu == "Attendance Records":

    st.header("📋 Attendance History")

    records = pd.read_sql_query("""
        SELECT
            students.student_id,
            students.name,
            students.course,
            attendance.date,
            attendance.time,
            attendance.status
        FROM attendance
        JOIN students
        ON students.student_id = attendance.student_id
        ORDER BY attendance.date DESC
    """, conn)

    if records.empty:
        st.info("No attendance records found.")

    else:
        st.dataframe(
            records,
            use_container_width=True
        )

        csv = records.to_csv(index=False).encode("utf-8")

        st.download_button(
            "📥 Download Attendance Report",
            data=csv,
            file_name="attendance_report.csv",
            mime="text/csv"
        )

conn.close()
