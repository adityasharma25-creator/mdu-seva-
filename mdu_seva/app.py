from flask import Flask, render_template, request, redirect, session, jsonify
import sqlite3

import os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "mdu_seva_secret"




# ================= DATABASE INIT =================

# Always use database in the same folder as this app (so path is consistent)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        password TEXT,
        role TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS complaints(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        description TEXT,
        category TEXT,
        status TEXT DEFAULT 'Pending',
        assigned_staff TEXT,
        assigned_teacher_name TEXT,
        assigned_teacher_phone TEXT
    )
    """)

    # Backwards-compat: add teacher columns if table already existed without them
    try:
        cursor.execute("ALTER TABLE complaints ADD COLUMN assigned_teacher_name TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute("ALTER TABLE complaints ADD COLUMN assigned_teacher_phone TEXT")
    except sqlite3.OperationalError:
        pass

    # Create first admin if no admin exists (so you can always log in as admin)
    cursor.execute("SELECT COUNT(*) FROM users WHERE role='admin'")
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
            ("Super Admin", "admin@mdu.edu", generate_password_hash("Admin@123"), "admin"),
        )

    conn.commit()
    conn.close()

init_db()


def ai_categorize(text):
    text = text.lower()
    if "hostel" in text: return "Hostel"
    if "exam" in text or "result" in text: return "Examination"
    if "fee" in text or "money" in text or "pay" in text: return "Finance"
    if "room" in text or "water" in text or "light" in text: return "Infrastructure"
    if "class" in text or "teacher" in text or "study" in text: return "Academics"
    return "General"


# ================= ROUTES =================

@app.route("/")
def home():
    return redirect("/login")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            session["user_name"] = user["name"]

            if user["role"] == "admin":
                return redirect("/admin")
            else:
                return redirect("/student")

        # invalid credentials
        return render_template("login.html", error="Invalid email or password.")

    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        # All self-registered users are students; admin role is only set manually in DB
        role = "student"

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE email=?", (email,))
        existing = cursor.fetchone()

        if existing:
            conn.close()
            return render_template("signup.html", error="An account with this email already exists.")

        password_hash = generate_password_hash(password)

        cursor.execute(
            "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
            (name, email, password_hash, role),
        )
        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("signup.html")


@app.route("/student")
def student_dashboard():
    if session.get("role") != "student":
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM complaints WHERE student_id=?", (session["user_id"],))
    complaints = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return render_template(
        "student_dashboard.html",
        complaints=complaints,
        title="Student Dashboard - MDU Seva",
        header_title="Student Service Portal",
        header_subtitle="Submit your grievances, track progress, and stay informed.",
    )


@app.route("/admin")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT
            complaints.*,
            users.name AS student_name,
            users.email AS student_email
        FROM complaints
        LEFT JOIN users ON users.id = complaints.student_id
        """
    )
    complaints = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return render_template(
        "admin_dashboard.html",
        complaints=complaints,
        title="Admin Dashboard - MDU Seva",
        header_title="Admin Control Panel",
        header_subtitle="Review, prioritize, and resolve student complaints efficiently.",
    )


@app.route("/submit_complaint", methods=["POST"])
def submit_complaint():
    if not session.get("user_id"):
        return redirect("/login")
        
    description = request.form["description"]
    category = ai_categorize(description)

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO complaints(student_id, description, category)
    VALUES (?, ?, ?)
    """, (session["user_id"], description, category))
    conn.commit()
    conn.close()

    return redirect("/student")


@app.route("/update_status", methods=["POST"])
def update_status():
    complaint_id = request.form["id"]
    status = request.form["status"]
     # optional teacher assignment details from admin
    teacher_name = request.form.get("assigned_teacher_name", "").strip()
    teacher_phone = request.form.get("assigned_teacher_phone", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE complaints SET status=?, assigned_teacher_name=?, assigned_teacher_phone=? WHERE id=?",
        (status, teacher_name, teacher_phone, complaint_id),
    )
    conn.commit()
    conn.close()

    return redirect("/admin")


@app.route("/admin/manage-users", methods=["GET", "POST"])
def manage_users():
    if session.get("role") != "admin":
        return redirect("/login")

    message = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cursor.fetchone()

        if not user:
            message = f"No user found with email {email}."
        else:
            cursor.execute("UPDATE users SET role='admin' WHERE email=?", (email,))
            conn.commit()
            message = f"{email} is now an admin."

        conn.close()

    return render_template(
        "manage_users.html",
        message=message,
        complaints=[],  # for stats header in dashboard_base
        title="Manage Users - MDU Seva",
        header_title="Admin Management",
        header_subtitle="Promote existing users to admin.",
    )


@app.route("/create-first-admin")
def create_first_admin():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users WHERE role='admin'")
    count = cursor.fetchone()[0]

    if count == 0:
        password_hash = generate_password_hash("Admin@123")
        cursor.execute(
            "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
            ("Super Admin", "admin@mdu.edu", password_hash, "admin"),
        )
        conn.commit()
        msg = "First admin created. Email: admin@mdu.edu, Password: Admin@123"
    else:
        msg = "Admin already exists. You can log in or use /admin/manage-users."

    conn.close()
    return msg

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


if __name__ == "__main__":
    app.run(debug=True)