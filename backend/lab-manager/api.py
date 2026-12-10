"""api.py — ประตูของ Lab Manager รับคำสั่งจาก Platform ทาง HTTP ที่พอร์ต 8000
แต่ละ route แค่ อ่าน JSON → เรียกฟังก์ชันใน docker_client.py → ตอบ JSON
ทุก route (ยกเว้น /health) ต้องมี X-API-Key ที่ถูกต้อง มีแค่ Platform ที่รู้ key นี้
→ งานจริงอยู่ที่ docker_client.py; ฝั่งผู้ส่งคือ platform-backend/lab_client.py
"""

import os
import importlib
import threading
import time
import secrets
from functools import wraps

from flask import Flask, request, jsonify
import docker_client as dc
from logsetup import setup_logging

log = setup_logging("lab-manager")

app = Flask(__name__)
manager = dc.LabManager()


@app.after_request
def add_cors_headers(response):
    """เปิด CORS (ความปลอดภัยจริงอยู่ที่ X-API-Key ไม่ใช่ CORS)"""
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-API-Key"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
    return response


def _allowed_challenges() -> set:
    """รายชื่อด่านที่อนุญาตให้สร้างห้อง (อ่านสดจาก docker_client ทุกครั้ง รองรับ reload หลังเพิ่ม/ลบด่าน)"""
    return set(dc.CHALLENGE_PROFILES.keys()) - {"default"}


API_KEY = os.environ.get("LAB_API_KEY", "dev-secret-key-change-me")  # ต้องตรงกับฝั่ง Platform (.env)
DEFAULT_TTL = int(os.environ.get("LAB_TTL_SECONDS", "3600"))         # อายุห้องเริ่มต้น 1 ชม.


def require_api_key(f):
    """ยามเฝ้าประตู: route ที่แปะ decorator นี้ ต้องมี X-API-Key ถูกต้อง ไม่งั้นตอบ 401"""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if request.headers.get("X-API-Key") != API_KEY:
            return jsonify({"error": "unauthorized — ต้องมี X-API-Key ที่ถูกต้อง"}), 401
        return f(*args, **kwargs)
    return wrapper


@app.route("/health", methods=["GET"])
def health():
    """เช็กว่า Lab Manager ยังทำงานอยู่ (ไม่ต้องมี key)"""
    return jsonify({"status": "ok"}), 200


@app.route("/labs", methods=["POST"])
@require_api_key
def create_lab():
    """สร้างห้องใหม่ — รับ {challenge_id, user_id, ttl_seconds}, ตอบข้อมูลห้อง รหัส 201
    → เรียก docker_client:start_lab
    """
    data = request.get_json(silent=True) or {}
    challenge_id = data.get("challenge_id")
    user_id = data.get("user_id")
    ttl = int(data.get("ttl_seconds", DEFAULT_TTL))

    if not challenge_id or not user_id:
        return jsonify({"error": "ต้องส่ง challenge_id และ user_id มาด้วย"}), 400
    # ชื่อด่านต้องอยู่ใน whitelist (กันสร้างห้องเปล่าที่ไม่มีเว็บ เปลืองเครื่อง)
    if challenge_id not in _allowed_challenges():
        return jsonify({
            "error": f"ไม่รู้จัก challenge '{challenge_id}'",
            "allowed": sorted(_allowed_challenges()),
        }), 400

    # start_lab แปลง error ของ Docker เป็น RuntimeError ไว้แล้ว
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
    """ดูห้องทั้งหมดที่กำลังรัน → เรียก docker_client:list_labs"""
    return jsonify({"labs": manager.list_labs()}), 200


@app.route("/labs/<container_id>", methods=["DELETE"])
@require_api_key
def delete_lab(container_id):
    """ลบห้อง (ผู้เล่นกดหยุด) — ตอบ 200 เสมอ (stopped หรือ already_gone)
    → เรียก docker_client:stop_lab
    """
    result = manager.stop_lab(container_id)
    log.info("lab stopped: container=%s status=%s", container_id, result.get("status"))
    return jsonify(result), 200


@app.route("/labs/<container_id>/verify", methods=["POST"])
@require_api_key
def verify_flag(container_id):
    """ตรวจ flag — รับ {flag}, ตอบ {correct: true/false}
    → เรียก docker_client:verify_flag
    """
    data = request.get_json(silent=True) or {}
    submitted = data.get("flag")
    if not submitted:
        return jsonify({"error": "ต้องส่ง flag มาด้วย"}), 400
    result = manager.verify_flag(container_id, submitted)
    return jsonify(result), 200


# ---------- Build image ใหม่ (ตอน admin เพิ่มด่านแบบอัปโหลด) ----------
# build ทีละงาน (มี lock), รันใน background thread, frontend ถามสถานะที่ /build/<id>
BUILDS = {}                      # build_id -> {status, log, started, finished}
_build_lock = threading.Lock()


def _run_build(build_id: str):
    job = BUILDS[build_id]

    def on_log(line: str):
        job["log"].append(line)
        if len(job["log"]) > 400:        # เก็บแค่ 400 บรรทัดท้าย กันบวม
            del job["log"][:-400]

    try:
        manager.build_image(on_log=on_log)
        _reload_challenge_config()       # สำเร็จ -> เห็นด่าน/port ใหม่โดยไม่ต้อง restart
        job["status"] = "success"
        log.info("build %s: success", build_id)
    except Exception as e:
        job["status"] = "failed"
        job["error"] = str(e)
        log.error("build %s: failed: %s", build_id, e)
    finally:
        job["finished"] = time.time()
        _build_lock.release()


def _reload_challenge_config():
    """reload docker_client ให้เห็นด่าน/port ที่เพิ่งต่อสายเข้ามา โดยไม่ต้อง restart"""
    global manager
    importlib.reload(dc)
    manager = dc.LabManager()
    log.info("docker_client reloaded — challenges now: %s", sorted(_allowed_challenges()))


@app.route("/build", methods=["POST"])
@require_api_key
def start_build():
    """เริ่ม build image ใหม่แบบ background (มีงานอยู่แล้วตอบ 409) → เรียก docker_client:build_image"""
    if not _build_lock.acquire(blocking=False):
        return jsonify({"error": "มีงาน build กำลังทำอยู่ — รอให้เสร็จก่อน"}), 409

    build_id = secrets.token_hex(6)
    BUILDS[build_id] = {
        "status": "building", "log": [], "error": None,
        "started": time.time(), "finished": None,
    }
    threading.Thread(target=_run_build, args=(build_id,), daemon=True).start()
    log.info("build %s: started", build_id)
    return jsonify({"build_id": build_id, "status": "building"}), 202


@app.route("/reload", methods=["POST"])
@require_api_key
def reload_config():
    """reload รายชื่อด่าน (เรียกหลังลบด่าน ให้เห็น port ที่คืนมา)"""
    _reload_challenge_config()
    return jsonify({
        "status": "reloaded",
        "challenges": sorted(_allowed_challenges()),
    }), 200


@app.route("/build/<build_id>", methods=["GET"])
@require_api_key
def build_status(build_id):
    """ดูสถานะ build + log ท้ายๆ (frontend ถามเป็นระยะ)"""
    job = BUILDS.get(build_id)
    if not job:
        return jsonify({"error": "ไม่พบงาน build นี้"}), 404
    return jsonify({
        "build_id": build_id,
        "status": job["status"],
        "error": job["error"],
        "log_tail": job["log"][-40:],
    }), 200


# ---------- ภารโรง (reaper): เก็บห้องหมดเวลา/พัง ทุก 60 วินาที ----------
def _reaper_loop():
    """วนไม่รู้จบ: เก็บกวาด → นอน 60 วิ → เก็บกวาด (รอบไหนพังก็ log แล้ววนต่อ)
    → เรียก docker_client:reap_expired
    """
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
    """เปิดภารโรงเป็น thread เบื้องหลัง (daemon=True = ปิดตามโปรแกรมหลัก)"""
    t = threading.Thread(target=_reaper_loop, daemon=True)
    t.start()
    log.info("background reaper started (checks every 60s)")


if __name__ == "__main__":
    log.info("Lab Manager starting on port 8000")
    start_reaper()
    app.run(host="0.0.0.0", port=8000, debug=False)
