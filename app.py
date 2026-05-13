from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from datetime import datetime

app = Flask(__name__)

def get_db_connection():
    conn = sqlite3.connect("referral_system.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_email TEXT NOT NULL,
            job_title TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ? AND password = ?",
            (email, password)
        ).fetchone()
        conn.close()

        if user:
            return redirect(url_for("dashboard_page"))
        return "Invalid email or password"

    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register_page():
    if request.method == "POST":
        full_name = request.form.get("full_name")
        email = request.form.get("email")
        password = request.form.get("password")
        role = request.form.get("role")

        conn = get_db_connection()
        try:
            conn.execute(
                "INSERT INTO users (full_name, email, password, role) VALUES (?, ?, ?, ?)",
                (full_name, email, password, role)
            )
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return "Email already exists"

        conn.close()
        return redirect(url_for("home"))

    return render_template("register.html")

@app.route("/dashboard", methods=["GET", "POST"])
def dashboard_page():
    conn = get_db_connection()

    if request.method == "POST":
        candidate_email = request.form.get("candidate_email")
        job_title = request.form.get("job_title")
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        existing_referral = conn.execute(
            "SELECT * FROM referrals WHERE candidate_email = ? AND job_title = ?",
            (candidate_email, job_title)
        ).fetchone()

        if existing_referral:
            referrals = conn.execute(
                "SELECT * FROM referrals ORDER BY id DESC"
            ).fetchall()
            conn.close()
            return render_template(
                "dashboard.html",
                referrals=referrals,
                error="Referral already exists."
            )

        conn.execute(
            "INSERT INTO referrals (candidate_email, job_title, status, created_at) VALUES (?, ?, ?, ?)",
            (candidate_email, job_title, "Pending", created_at)
        )
        conn.commit()

    referrals = conn.execute(
        "SELECT * FROM referrals ORDER BY id DESC"
    ).fetchall()
    conn.close()

    return render_template("dashboard.html", referrals=referrals)

@app.route("/update-status", methods=["POST"])
def update_status():
    referral_id = request.form.get("referral_id")
    status = request.form.get("status")

    conn = get_db_connection()
    conn.execute(
        "UPDATE referrals SET status = ? WHERE id = ?",
        (status, referral_id)
    )
    conn.commit()
    conn.close()

    return redirect(url_for("dashboard_page"))

@app.route("/apply", methods=["GET", "POST"])
def apply_page():
    if request.method == "POST":
        full_name = request.form.get("full_name")
        candidate_email = request.form.get("candidate_email")
        job_title = request.form.get("job_title")

        conn = get_db_connection()
        conn.execute(
            "INSERT INTO referrals (candidate_email, job_title, status, created_at) VALUES (?, ?, ?, ?)",
            (candidate_email, job_title, "Pending", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
        conn.close()

        return render_template("apply.html", message="Application submitted successfully.")

    return render_template("apply.html")

if __name__ == "__main__":
    init_db()
    app.run(debug=True)