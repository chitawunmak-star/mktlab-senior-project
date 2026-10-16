"""
Challenge: SQLi-Login (ความยาก: Easy)
ช่องโหว่: SQL Injection แบบ classic ใน login form (string concatenation)

จุดประสงค์ทางการศึกษา:
  ผู้เรียนต้อง bypass login โดยไม่รู้รหัสผ่านจริง ผ่านการฉีด payload เช่น
      username: admin' --
      password: (อะไรก็ได้)
  เมื่อ bypass สำเร็จ ระบบจะแสดง flag ให้

หมายเหตุด้านความปลอดภัยของตัวแล็บเอง (ไม่ใช่ช่องโหว่ที่ต้องการให้เจาะ):
  - รันด้วย non-root user (กำหนดใน Dockerfile)
  - ไม่ import os/subprocess ให้ผู้เรียนใช้ยิง RCE ต่อยอดจากช่องโหว่นี้ได้
  - DB เป็น SQLite ในเครื่อง container เท่านั้น ไม่เชื่อมต่อออกนอก container
  - FLAG ถูก seed จาก environment variable ไม่ hardcode ในซอร์ส เพื่อให้สุ่ม flag ต่อ instance ได้ในอนาคต (รองรับ multi-tenant)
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

        # ========================================================
        # ช่องโหว่ตัวนี้ตั้งใจ: SQL query ถูกสร้างด้วย string formatting
        # ตรงนี้คือ "โจทย์" ของผู้เรียน ห้ามแก้เป็น parameterized query
        # ========================================================
        query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"

        db = get_db()
        cur = db.cursor()
        try:
            cur.execute(query)
            user = cur.fetchone()
        except sqlite3.Error as e:
            # แสดง error ของ SQL ออกมาด้วย (ช่วยให้ผู้เรียนฝึก error-based enumeration ได้)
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
