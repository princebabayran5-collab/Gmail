
from flask import Flask, request, jsonify, send_from_directory
import sqlite3
import os
import hmac
from datetime import datetime, timezone

app = Flask(__name__)

DB_PATH = os.environ.get("DB_PATH", "inventory.db")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS demo_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

init_db()

@app.route("/")
def home():
    return send_from_directory(".", "index.html")

@app.route("/<path:filename>")
def files(filename):
    return send_from_directory(".", filename)

@app.route("/submit", methods=["POST"])
def submit():
    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip()
    message = str(data.get("message", "")).strip()

    if not email or not message:
        return jsonify({"error": "Email and message are required"}), 400

    if len(email) > 254 or len(message) > 500:
        return jsonify({"error": "Input too long"}), 400

    with get_db() as conn:
        conn.execute(
            """INSERT INTO demo_attempts
               (email, message, created_at)
               VALUES (?, ?, ?)""",
            (email, message, datetime.now(timezone.utc).isoformat())
        )

    return jsonify({"success": True}), 201

@app.route("/records", methods=["GET"])
def records():
    supplied_token = request.headers.get("X-Admin-Token", "")

    if not ADMIN_TOKEN or not hmac.compare_digest(
        supplied_token, ADMIN_TOKEN
    ):
        return jsonify({"error": "Unauthorized"}), 401

    with get_db() as conn:
        rows = conn.execute(
            """SELECT id, email, message, created_at
               FROM demo_attempts ORDER BY id DESC"""
        ).fetchall()

    return jsonify([dict(row) for row in rows])

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
