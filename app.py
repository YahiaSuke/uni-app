import os
import time
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, Response
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://uniuser:unipass@db:5432/unidb")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "admin123")

def get_db_connection():
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)

def init_db():
    for _ in range(10):
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS departments (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(150) NOT NULL,
                    description TEXT NOT NULL
                );
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS announcements (
                    id SERIAL PRIMARY KEY,
                    title VARCHAR(200) NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cur.execute("SELECT COUNT(*) FROM departments;")
            if cur.fetchone()["count"] == 0:
                cur.executemany(
                    "INSERT INTO departments (name, description) VALUES (%s, %s);",
                    [
                        ("Computer Science", "Focuses on algorithms, AI, software engineering, and cloud computing."),
                        ("Electrical Engineering", "Covers circuits, embedded systems, and telecommunications."),
                        ("Mathematics", "Pure and applied mathematics, statistics, and data modeling.")
                    ]
                )
            cur.execute("SELECT COUNT(*) FROM announcements;")
            if cur.fetchone()["count"] == 0:
                cur.executemany(
                    "INSERT INTO announcements (title, content) VALUES (%s, %s);",
                    [
                        ("Welcome to the New Semester", "Classes begin on Sunday. Check your department schedule."),
                        ("Cloud Computing Workshop", "Join us in Lab 3 this Thursday at 10:00 AM."),
                        ("Library Extended Hours", "The central library is now open until 8:00 PM during exams.")
                    ]
                )
            conn.commit()
            cur.close()
            conn.close()
            print("Database initialized successfully.")
            return
        except Exception as e:
            print(f"Waiting for database... ({e})")
            time.sleep(2)

def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or auth.username != ADMIN_USER or auth.password != ADMIN_PASS:
            return Response(
                "Authentication required.", 401,
                {"WWW-Authenticate": 'Basic realm="Admin Area"'}
            )
        return f(*args, **kwargs)
    return decorated

@app.route("/")
def index():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM announcements ORDER BY created_at DESC LIMIT 3;")
    latest_announcements = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("index.html", announcements=latest_announcements)

@app.route("/departments")
def departments():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM departments ORDER BY id ASC;")
    depts = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("departments.html", departments=depts)

@app.route("/announcements")
def announcements():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM announcements ORDER BY created_at DESC;")
    all_announcements = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("announcements.html", announcements=all_announcements)

@app.route("/admin", methods=["GET", "POST"])
@requires_auth
def admin():
    conn = get_db_connection()
    cur = conn.cursor()
    if request.method == "POST":
        title = request.form.get("title")
        content = request.form.get("content")
        if title and content:
            cur.execute(
                "INSERT INTO announcements (title, content) VALUES (%s, %s);",
                (title, content)
            )
            conn.commit()
        return redirect(url_for("admin"))
    cur.execute("SELECT * FROM announcements ORDER BY created_at DESC;")
    all_announcements = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("admin.html", announcements=all_announcements)

@app.route("/admin/edit/<int:ann_id>", methods=["POST"])
@requires_auth
def edit_announcement(ann_id):
    title = request.form.get("title")
    content = request.form.get("content")
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE announcements SET title = %s, content = %s WHERE id = %s;",
        (title, content, ann_id)
    )
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for("admin"))

@app.route("/admin/delete/<int:ann_id>", methods=["POST"])
@requires_auth
def delete_announcement(ann_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM announcements WHERE id = %s;", (ann_id,))
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for("admin"))

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
