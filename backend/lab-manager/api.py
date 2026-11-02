"""
api.py — REST API ห่อ LabManager ให้ Platform เรียกใช้ผ่าน HTTP

Endpoints:
  GET  /health                     เช็คว่า API ยังมีชีวิต
  POST /labs                       สร้าง lab ใหม่ให้ user       (body: challenge_id, user_id)
  GET  /labs                       ดู lab ที่รันอยู่ทั้งหมด
  DELETE /labs/<container_id>       หยุด+ลบ lab
  POST /labs/<container_id>/verify  ตรวจ flag                    (body: flag)
  POST /build                      build image ใหม่ (เพิ่มด่านแบบอัปโหลด) — background
  GET  /build/<build_id>           ดูสถานะ build + log

หมายเหตุ: API ภายในสำหรับให้ Platform เรียก มี X-API-Key กั้น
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
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-API-Key"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
    return response


def _allowed_challenges() -> set:
    """อ่าน whitelist ปัจจุบันจาก docker_client สดๆ (เผื่อ reload หลัง build)"""
    return set(dc.CHALLENGE_PROFILES.keys()) - {"default"}


API_KEY = os.environ.get("LAB_API_KEY", "dev-secret-key-change-me")
DEFAULT_TTL = int(os.environ.get("LAB_TTL_SECONDS", "3600"))


def require_api_key(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if request.headers.get("X-API-Key") != API_KEY:
            return jsonify({"error": "unauthorized — ต้องมี X-API-Key ที่ถูกต้อง"}), 401
        return f(*args, **kwargs)
    return wrapper


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/labs", methods=["POST"])
@require_api_key
def create_lab():
    data = request.get_json(silent=True) or {}
    challenge_id = data.get("challenge_id")
    user_id = data.get("user_id")
    ttl = int(data.get("ttl_seconds", DEFAULT_TTL))

    if not challenge_id or not user_id:
        return jsonify({"error": "ต้องส่ง challenge_id และ user_id มาด้วย"}), 400
    if challenge_id not in _allowed_challenges():
        return jsonify({
            "error": f"ไม่รู้จัก challenge '{challenge_id}'",
            "allowed": sorted(_allowed_challenges()),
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
    return jsonify({"labs": manager.list_labs()}), 200


@app.route("/labs/<container_id>", methods=["DELETE"])
@require_api_key
def delete_lab(container_id):
    result = manager.stop_lab(container_id)
    log.info("lab stopped: container=%s status=%s", container_id, result.get("status"))
    return jsonify(result), 200


@app.route("/labs/<container_id>/verify", methods=["POST"])
@require_api_key
def verify_flag(container_id):
    data = request.get_json(silent=True) or {}
    submitted = data.get("flag")
    if not submitted:
        return jsonify({"error": "ต้องส่ง flag มาด้วย"}), 400
    result = manager.verify_flag(container_id, submitted)
    return jsonify(result), 200


# ==========================================================================
# Build image ใหม่ (ใช้ตอน admin เพิ่มด่านแบบอัปโหลดสคริปต์)
#   - build ทีละงานเท่านั้น (มี lock) กันชนกัน
#   - รันใน background thread แล้วให้ frontend ถามสถานะเป็นระยะที่ /build/<id>
#   - สำเร็จแล้ว reload docker_client เพื่อให้เห็นด่าน/port ใหม่ (ไม่ต้อง restart)
# ==========================================================================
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
        # build สำเร็จ -> โหลด config ด่านใหม่เข้ามา (ports/profiles/whitelist)
        _reload_challenge_config()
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
    """reload docker_client -> เห็นด่าน/port ที่เพิ่งต่อสายเข้ามาโดยไม่ต้อง restart"""
    global manager
    importlib.reload(dc)
    manager = dc.LabManager()
    log.info("docker_client reloaded — challenges now: %s", sorted(_allowed_challenges()))


@app.route("/build", methods=["POST"])
@require_api_key
def start_build():
    # build ทีละงาน: ถ้ามีงานอยู่แล้ว ปฏิเสธ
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
    """reload รายชื่อด่านจาก docker_client (เรียกหลังลบด่าน — ให้เห็น port ที่คืนมา)"""
    _reload_challenge_config()
    return jsonify({
        "status": "reloaded",
        "challenges": sorted(_allowed_challenges()),
    }), 200


@app.route("/build/<build_id>", methods=["GET"])
@require_api_key
def build_status(build_id):
    job = BUILDS.get(build_id)
    if not job:
        return jsonify({"error": "ไม่พบงาน build นี้"}), 404
    return jsonify({
        "build_id": build_id,
        "status": job["status"],
        "error": job["error"],
        "log_tail": job["log"][-40:],     # ส่งแค่ 40 บรรทัดท้ายให้ frontend
    }), 200


# ==========================================================================
# Background reaper: เก็บ container หมดอายุทุก 60 วินาที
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
    t = threading.Thread(target=_reaper_loop, daemon=True)
    t.start()
    log.info("background reaper started (checks every 60s)")


if __name__ == "__main__":
    log.info("Lab Manager starting on port 8000")
    start_reaper()
    app.run(host="0.0.0.0", port=8000, debug=False)
