"""
auth.py — ระบบ register / login / JWT ของ Platform

ความปลอดภัยที่ฝังไว้ (เขียนลงเล่มได้):
  - รหัสผ่านแฮชด้วย bcrypt (salt อัตโนมัติ) ไม่เก็บ plaintext
  - JWT มีวันหมดอายุ (exp) เซ็นด้วย secret จาก env
  - error ตอน login ไม่บอกว่า "ไม่มี user" หรือ "รหัสผิด" แยกกัน
    (กัน user enumeration — ไม่ให้คนเดาว่า email ไหนมีในระบบ)
  - validate ความยาว/รูปแบบ input ก่อนบันทึก
"""

import os
import re
import datetime
from functools import wraps

import bcrypt
import jwt
from flask import request, jsonify

import db

# secret สำหรับเซ็น JWT — ต้องตั้งใน env จริง (ห้าม hardcode ตอน prod)
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-jwt-secret-change-me")
JWT_ALGO = "HS256"
JWT_EXPIRE_HOURS = int(os.environ.get("JWT_EXPIRE_HOURS", "12"))

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ==========================================================================
# ฟังก์ชันช่วย
# ==========================================================================
def hash_password(plain: str) -> str:
    """แฮชรหัสผ่านด้วย bcrypt (เก็บลง DB เป็น string)"""
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    """เทียบรหัสที่กรอก กับ hash ใน DB"""
    try:
        return bcrypt.checkpw(plain.encode(), hashed.encode())
    except (ValueError, TypeError):
        return False


def make_token(user_id: int, username: str, is_admin: bool = False) -> str:
    """สร้าง JWT ให้ user หลัง login สำเร็จ"""
    payload = {
        "user_id": user_id,
        "username": username,
        "is_admin": bool(is_admin),   # ใส่สิทธิ์ admin ลง token เลย (frontend เอาไปเช็คได้)
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=JWT_EXPIRE_HOURS),
        "iat": datetime.datetime.utcnow(),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)


def decode_token(token: str):
    """ถอด JWT คืน payload ถ้า valid, คืน None ถ้าหมดอายุ/ปลอม"""
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])
    except jwt.PyJWTError:
        return None


def require_auth(f):
    """
    decorator กั้น endpoint ที่ต้อง login
    frontend ส่ง token มาใน header: Authorization: Bearer <token>
    """
    @wraps(f)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify({"error": "ต้อง login ก่อน (ไม่มี token)"}), 401
        token = header[7:]
        payload = decode_token(token)
        if not payload:
            return jsonify({"error": "token ไม่ถูกต้องหรือหมดอายุ"}), 401
        # แนบข้อมูล user ให้ endpoint ใช้ต่อ
        request.user = payload
        return f(*args, **kwargs)
    return wrapper


def require_admin(f):
    """
    decorator กั้น endpoint ที่ต้องเป็น admin เท่านั้น
    (เช่น เพิ่ม/แก้/ลบบทเรียนในหน้า admin)
    """
    @wraps(f)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify({"error": "ต้อง login ก่อน (ไม่มี token)"}), 401
        payload = decode_token(header[7:])
        if not payload:
            return jsonify({"error": "token ไม่ถูกต้องหรือหมดอายุ"}), 401
        if not payload.get("is_admin"):
            return jsonify({"error": "ต้องเป็นผู้ดูแลระบบ (admin) เท่านั้น"}), 403
        request.user = payload
        return f(*args, **kwargs)
    return wrapper


# ==========================================================================
# Handlers (เรียกจาก routes ใน app.py)
# ==========================================================================
def register():
    """
    POST /auth/register
    body: {"username", "email", "password"}
    """
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    # ---- validate input ----
    if not username or not email or not password:
        return jsonify({"error": "กรอก username, email, password ให้ครบ"}), 400
    if len(username) < 3 or len(username) > 50:
        return jsonify({"error": "username ต้องยาว 3-50 ตัวอักษร"}), 400
    if not EMAIL_RE.match(email):
        return jsonify({"error": "รูปแบบ email ไม่ถูกต้อง"}), 400
    if len(password) < 8:
        return jsonify({"error": "รหัสผ่านต้องยาวอย่างน้อย 8 ตัวอักษร"}), 400

    # ---- เช็คซ้ำ ----
    if db.query_one("SELECT id FROM users WHERE username = %s", (username,)):
        return jsonify({"error": "username นี้ถูกใช้แล้ว"}), 409
    if db.query_one("SELECT id FROM users WHERE email = %s", (email,)):
        return jsonify({"error": "email นี้ถูกใช้แล้ว"}), 409

    # ---- บันทึก (แฮชรหัสก่อน) ----
    user_id = db.execute(
        "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
        (username, email, hash_password(password)),
    )

    # user ที่สมัครใหม่เป็นผู้ใช้ธรรมดาเสมอ (is_admin = False)
    token = make_token(user_id, username, False)
    return jsonify({
        "message": "สมัครสมาชิกสำเร็จ",
        "token": token,
        "user": {"id": user_id, "username": username, "email": email, "is_admin": False},
    }), 201


def login():
    """
    POST /auth/login
    body: {"username", "password"}  (จะ login ด้วย username หรือ email ก็ได้)
    """
    data = request.get_json(silent=True) or {}
    identifier = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not identifier or not password:
        return jsonify({"error": "กรอก username และ password"}), 400

    # หา user ด้วย username หรือ email
    user = db.query_one(
        "SELECT id, username, email, password_hash, is_admin FROM users WHERE username = %s OR email = %s",
        (identifier, identifier.lower()),
    )

    # *** กัน user enumeration: ไม่ว่าจะไม่เจอ user หรือรหัสผิด ตอบเหมือนกัน ***
    if not user or not verify_password(password, user["password_hash"]):
        return jsonify({"error": "username หรือรหัสผ่านไม่ถูกต้อง"}), 401

    # อัปเดตเวลา login ล่าสุด
    db.execute("UPDATE users SET last_login_at = NOW() WHERE id = %s", (user["id"],))

    is_admin = bool(user.get("is_admin"))
    token = make_token(user["id"], user["username"], is_admin)
    return jsonify({
        "message": "เข้าสู่ระบบสำเร็จ",
        "token": token,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "is_admin": is_admin,
        },
    }), 200


def me():
    """
    GET /auth/me  (ต้องแนบ token)
    คืนข้อมูล user ปัจจุบัน — ให้ frontend เช็คว่า token ยัง valid ไหม
    """
    uid = request.user["user_id"]
    user = db.query_one(
        "SELECT id, username, email, created_at, last_login_at, is_admin FROM users WHERE id = %s",
        (uid,),
    )
    if not user:
        return jsonify({"error": "ไม่พบผู้ใช้"}), 404
    # แปลง datetime เป็น string ให้ส่ง JSON ได้
    for k in ("created_at", "last_login_at"):
        if user.get(k):
            user[k] = user[k].isoformat()
    user["is_admin"] = bool(user.get("is_admin"))
    return jsonify({"user": user}), 200
