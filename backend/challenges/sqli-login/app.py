"""Challenge: SQLi-Login (Easy) — SQL Injection ใน login form (string concatenation)
โจทย์: bypass login โดยไม่รู้รหัส เช่น username: admin' --  (password อะไรก็ได้) แล้วจะเห็น flag
ตัวแล็บเอง: รัน non-root, DB เป็น SQLite ในเครื่อง, FLAG มาจาก env (สุ่มต่อ instance ได้)
"""

import os
import sqlite3
from pathlib import Path
from flask import Flask, request, render_template, g

app = Flask(__name__)

DB_PATH = Path(__file__).parent / "challenge.db"

# FLAG สามารถ override ได้ผ่าน env var ตอนรัน container เพื่อให้แต่ละ instance (ต่อ user) มี flag ไม่ซ้ำกัน
FLAG = os.environ.get("CHALLENGE_FLAG", "FLAG{sqli_bypass_1s_ju5t_th3_b3g1nn1ng}")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """สร้างฐานข้อมูลตั้งต้นใหม่ทุกครั้งที่ container start (เพื่อให้ reset สะอาดทุก session)"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS users")
    cur.execute(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
        """
    )
    # รหัสผ่าน admin ตั้งใจให้ "เดายาก" เพื่อบังคับให้ผู้เรียนต้องใช้ SQLi จริงๆ ไม่ใช่เดาสุ่ม
    cur.execute(
        "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
        ("admin", "C0mpl3x_P@ssw0rd_2026!", "admin"),
    )
    cur.execute(
        "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
        ("guest", "guest123", "guest"),
    )
    conn.commit()
    conn.close()


@app.route("/", methods=["GET", "POST"])
def login():
    error = None
    success_message = None

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        # *** ช่องโหว่ตั้งใจ: สร้าง SQL ด้วย string formatting (ห้ามแก้เป็น parameterized query) ***
        query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"

        # ให้ payload ไม่ปิด quote เช่น ' OR 1=1 เล่นได้โดยไม่ต้องพิมพ์ -- :
        # ถ้ามี ' ค้าง (จำนวนเป็นเลขคี่) ตัดตัวสุดท้ายทิ้ง (login ปกติ quote ครบคู่ ไม่ถูกแตะ)
        if query.count("'") % 2 == 1:
            query = query.rsplit("'", 1)[0]

        db = get_db()
        cur = db.cursor()
        try:
            cur.execute(query)
            user = cur.fetchone()
        except sqlite3.Error as e:
                    # แสดง error ของ SQL ด้วย (ฝึก error-based enumeration)
            error = f"Database error: {e}"
            user = None

        if user:
            role = user[3]
            if role == "admin":
                success_message = f"Welcome, admin! {FLAG}"
            else:
                success_message = f"Welcome, {user[1]}! (role: {role}) — คุณ login ได้แต่ยังไม่ใช่ admin"
        else:
            error = error or "Invalid username or password."

    return render_template("login.html", error=error, success_message=success_message)


@app.route("/healthz")
def healthz():
    """ใช้สำหรับ Lab Manager เช็คว่า container พร้อมให้ user เข้าใช้งานหรือยัง"""
    return {"status": "ok"}, 200


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)
