"""
app.py — Platform Backend (Flask)

จุดเริ่มของ backend ฝั่ง Platform — รวม routes ทั้งหมด
ตอนนี้มีแค่ auth (register/login/me) ส่วนอื่น (บทเรียน, challenge list,
สร้าง lab token) จะเพิ่มทีหลัง

รัน: python app.py   ->   http://localhost:8001
"""

import os
from flask import Flask, jsonify, request

import auth
import dashboard
import catalog

app = Flask(__name__)


# ----- CORS: ให้ frontend (คนละ origin) เรียกได้ -----
@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return resp


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "platform-backend"}), 200


# ----- Auth routes -----
@app.route("/auth/register", methods=["POST"])
def route_register():
    return auth.register()


@app.route("/auth/login", methods=["POST"])
def route_login():
    return auth.login()


@app.route("/auth/me", methods=["GET"])
@auth.require_auth
def route_me():
    return auth.me()


# ----- Dashboard -----
@app.route("/dashboard", methods=["GET"])
@auth.require_auth
def route_dashboard():
    return dashboard.get_dashboard()


# ----- Challenge list (เผื่อหน้า challenges ใช้) -----
@app.route("/challenges", methods=["GET"])
def route_challenges():
    """รายการ challenge ทั้งหมด (เมตาดาต้าจากแคตตาล็อก)"""
    return jsonify({"challenges": catalog.CHALLENGES}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PLATFORM_PORT", "8001"))
    app.run(host="0.0.0.0", port=port, debug=False)
