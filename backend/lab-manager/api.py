"""
api.py — REST API ห่อ LabManager ให้ Dashboard ของเพื่อนเรียกใช้ผ่าน HTTP

นี่คือ "สะพาน" ระหว่าง Dashboard (ของเพื่อน) กับ Docker (ของเรา)
Dashboard ไม่ต้องรู้เรื่อง Docker เลย แค่ยิง HTTP request มาที่ endpoint พวกนี้

Endpoints:
  GET  /health                     เช็คว่า API ยังมีชีวิต
  POST /labs                       สร้าง lab ใหม่ให้ user       (body: challenge_id, user_id)
  GET  /labs                       ดู lab ที่รันอยู่ทั้งหมด
  DELETE /labs/<container_id>       หยุด+ลบ lab
  POST /labs/<container_id>/verify  ตรวจ flag                    (body: flag)

ความปลอดภัยที่ใส่ไว้ชั้นนี้:
  - ตรวจ input ทุกตัวก่อนส่งต่อ Docker (challenge_id ต้องอยู่ใน whitelist)
  - มี API key กั้นแบบง่ายๆ (ป้องกันคนนอกยิง API ตรงๆ มาสร้าง container รัว)
  - background thread เก็บ container หมดอายุทุก 60 วิ (timeout อัตโนมัติ)

*** หมายเหตุ: นี่เป็น API ภายในสำหรับให้ Dashboard เรียก ไม่ควรเปิดออกเน็ต
    ตรงๆ โดยไม่มี auth ที่แข็งแรงกว่านี้ (เขียน scope ข้อนี้ลงเล่มได้) ***
"""

import os
import threading
import time
from functools import wraps

from flask import Flask, request, jsonify
from docker_client import LabManager, CHALLENGE_PROFILES
from logsetup import setup_logging

log = setup_logging("lab-manager")

app = Flask(__name__)
manager = LabManager()


# ----- เปิด CORS แบบง่าย -----
# จำเป็นเพราะ demo dashboard (หน้าเว็บ) เรียก API ข้าม origin
# ตอน dev เปิดกว้าง (*) ได้ ตอน prod ควรจำกัดเป็น origin ของ Dashboard จริง
#
# Flask จัดการ OPTIONS preflight ให้เองอัตโนมัติสำหรับทุก route ที่มีอยู่
# เราแค่เติม CORS header ให้ทุก response ผ่าน after_request ก็พอ
@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-API-Key"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
    return response


# whitelist ของ challenge ที่อนุญาตให้สร้าง (กันคนส่งชื่อมั่วมา)
ALLOWED_CHALLENGES = set(CHALLENGE_PROFILES.keys()) - {"default"}

# API key ง่ายๆ สำหรับกั้น Dashboard <-> API (อ่านจาก env, มี default สำหรับ dev)
API_KEY = os.environ.get("LAB_API_KEY", "dev-secret-key-change-me")

# อายุ default ของ lab (วินาที) — 1 ชั่วโมง
DEFAULT_TTL = int(os.environ.get("LAB_TTL_SECONDS", "3600"))


def require_api_key(f):
    """decorator กั้น endpoint ด้วย API key (ส่งมาใน header X-API-Key)"""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if request.headers.get("X-API-Key") != API_KEY:
            return jsonify({"error": "unauthorized — ต้องมี X-API-Key ที่ถูกต้อง"}), 401
        return f(*args, **kwargs)
    return wrapper


@app.route("/health", methods=["GET"])
def health():
    """ให้ Dashboard เช็คว่า API พร้อมใช้งานไหม (ไม่ต้องใช้ API key)"""
    return jsonify({"status": "ok"}), 200


@app.route("/labs", methods=["POST"])
@require_api_key
def create_lab():
    """สร้าง lab ใหม่ — body JSON: {"challenge_id": "...", "user_id": "..."}"""
    data = request.get_json(silent=True) or {}
    challenge_id = data.get("challenge_id")
    user_id = data.get("user_id")
    ttl = int(data.get("ttl_seconds", DEFAULT_TTL))

    # ---- ตรวจ input ----
    if not challenge_id or not user_id:
        return jsonify({"error": "ต้องส่ง challenge_id และ user_id มาด้วย"}), 400
    if challenge_id not in ALLOWED_CHALLENGES:
        return jsonify({
            "error": f"ไม่รู้จัก challenge '{challenge_id}'",
            "allowed": sorted(ALLOWED_CHALLENGES),
        }), 400

    try:
        result = manager.start_lab(challenge_id, user_id, ttl_seconds=ttl)
        log.info("lab created: challenge=%s user=%s container=%s",
                 challenge_id, user_id, result.get("container_id"))
        return jsonify(result), 201
    except RuntimeError as e:
        log.error("lab create failed: challenge=%s user=%s err=%s", challenge_id, user_id, e)
        return jsonify({"error": str(e)}), 500


@app.route("/labs", methods=["GET"])
@require_api_key
def list_labs():
    """ดู lab ที่รันอยู่ทั้งหมด"""
    return jsonify({"labs": manager.list_labs()}), 200


@app.route("/labs/<container_id>", methods=["DELETE"])
@require_api_key
def delete_lab(container_id):
    """หยุด+ลบ lab ตาม container_id"""
    result = manager.stop_lab(container_id)
    log.info("lab stopped: container=%s status=%s", container_id, result.get("status"))
    return jsonify(result), 200


@app.route("/labs/<container_id>/verify", methods=["POST"])
@require_api_key
def verify_flag(container_id):
    """ตรวจ flag — body JSON: {"flag": "FLAG{...}"}"""
    data = request.get_json(silent=True) or {}
    submitted = data.get("flag")
    if not submitted:
        return jsonify({"error": "ต้องส่ง flag มาด้วย"}), 400

    result = manager.verify_flag(container_id, submitted)
    return jsonify(result), 200


# ==========================================================================
# Background reaper: เก็บ container หมดอายุทุก 60 วินาที (timeout อัตโนมัติ)
# ==========================================================================
def _reaper_loop():
    while True:
        try:
            result = manager.reap_expired()
            if result["count"] > 0:
                log.info("reaper cleaned %d expired/stale lab(s): %s",
                         result["count"], result["reaped"])
        except Exception as e:
            log.error("reaper error: %s", e)
        time.sleep(60)


def start_reaper():
    """สตาร์ท background thread สำหรับ timeout อัตโนมัติ"""
    t = threading.Thread(target=_reaper_loop, daemon=True)
    t.start()
    log.info("background reaper started (checks every 60s)")


if __name__ == "__main__":
    log.info("Lab Manager starting on port 8000")
    start_reaper()
    # host 0.0.0.0 เพื่อให้ Dashboard (คนละ container/เครื่อง) เรียกเข้ามาได้
    app.run(host="0.0.0.0", port=8000, debug=False)
