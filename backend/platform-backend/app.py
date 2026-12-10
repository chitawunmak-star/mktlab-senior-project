"""app.py — Platform Backend (Flask) รวม routes ทั้งหมด (auth, dashboard, challenges, lessons, admin, lab)
แต่ละ route ส่วนใหญ่แค่เรียกต่อไปยังโมดูลที่ทำงานจริง (auth.py, lessons.py, dynamic_challenges.py ฯลฯ)
รัน: python app.py -> http://localhost:8001
"""

import os
from flask import Flask, Response, jsonify, request

import auth
import dashboard
import catalog
import db
import lab_client
import lessons
import challenges_admin
import dynamic_challenges
import hints
import prelab
from logsetup import setup_logging

log = setup_logging("platform")

app = Flask(__name__)


@app.after_request
def log_request(resp):
    """บันทึก log ทุก request (ยกเว้น preflight OPTIONS)"""
    if request.method != "OPTIONS":
        log.info("%s %s -> %s", request.method, request.path, resp.status_code)
    return resp


@app.after_request
def cors(resp):
    """เปิด CORS ให้ frontend (คนละ origin) เรียกได้"""
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return resp


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "platform-backend"}), 200


# ----- Auth (→ auth.py) -----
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


@app.route("/auth/profile", methods=["PUT"])
@auth.require_auth
def route_update_profile():
    return auth.update_profile()


@app.route("/auth/change-password", methods=["POST"])
@auth.require_auth
def route_change_password():
    return auth.change_password()


# ----- Dashboard (→ dashboard.py) -----
@app.route("/dashboard", methods=["GET"])
@auth.require_auth
def route_dashboard():
    return dashboard.get_dashboard()


# ----- Challenge list -----
def _solved_ids_for_token() -> set:
    """อ่าน token แบบไม่บังคับ: มี token ถูกต้อง -> คืน set ของ challenge_id ที่ user คนนั้นเคยแก้สำเร็จ
    ไม่มี/ไม่ถูก -> คืน set ว่าง (เปิดดูคลังด่านโดยไม่ login ก็ยังได้ แค่ไม่มีป้าย "ผ่านแล้ว")
    """
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return set()
    payload = auth.decode_token(header[7:])
    if not payload:
        return set()
    conn = db.get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT challenge_id FROM challenge_solves WHERE user_id = %s",
            (payload["user_id"],),
        )
        return {r["challenge_id"] for r in cur.fetchall()}
    finally:
        conn.close()


@app.route("/challenges", methods=["GET"])
def route_challenges():
    """รายการด่านทั้งหมด (→ catalog.all_challenges) + เติม solved=true/false ให้แต่ละด่านถ้า login มา"""
    challenges = catalog.all_challenges()
    solved = _solved_ids_for_token()
    for c in challenges:
        c["solved"] = c["id"] in solved
    return jsonify({"challenges": challenges}), 200


@app.route("/challenges/<cid>/cover", methods=["GET"])
def route_challenge_cover(cid):
    """รูปปกการ์ดด่าน (public — <img> แนบ token ไม่ได้); ?v=<เวอร์ชัน> ทำให้ cache ได้นาน → catalog.get_cover"""
    found = catalog.get_cover(cid)
    if not found:
        return jsonify({"error": "ด่านนี้ไม่มีรูปปก"}), 404
    data, mimetype = found
    resp = Response(data, mimetype=mimetype)
    resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


# ----- Lessons (→ lessons.py) -----
@app.route("/lessons", methods=["GET"])
def route_lessons():
    """บทเรียนทั้งหมด (public — หน้า Learning Path ใช้)"""
    return lessons.get_lessons()


# ----- Admin: บทเรียน (ต้องเป็น admin) (→ lessons.py) -----
@app.route("/admin/lessons", methods=["POST"])
@auth.require_admin
def route_admin_create_lesson():
    return lessons.create_lesson()


@app.route("/admin/lessons/<int:lesson_id>", methods=["PUT"])
@auth.require_admin
def route_admin_update_lesson(lesson_id):
    return lessons.update_lesson(lesson_id)


@app.route("/admin/lessons/<int:lesson_id>", methods=["DELETE"])
@auth.require_admin
def route_admin_delete_lesson(lesson_id):
    return lessons.delete_lesson(lesson_id)


# ----- Admin: คลังด่าน (→ challenges_admin.py) -----
@app.route("/admin/challenges", methods=["GET"])
@auth.require_admin
def route_admin_list_challenges():
    return challenges_admin.list_admin()


@app.route("/admin/challenges", methods=["POST"])
@auth.require_admin
def route_admin_create_challenge():
    return challenges_admin.create()


@app.route("/admin/challenges/<cid>", methods=["PUT"])
@auth.require_admin
def route_admin_update_challenge(cid):
    return challenges_admin.update(cid)


@app.route("/admin/reorder/challenges", methods=["PUT"])
@auth.require_admin
def route_admin_reorder_challenges():
    """จัดลำดับด่านใหม่ (หน้า Challenges เรียงตามนี้)"""
    return challenges_admin.reorder()


@app.route("/admin/reorder/lessons", methods=["PUT"])
@auth.require_admin
def route_admin_reorder_lessons():
    """จัดลำดับบทเรียนใหม่ (หน้า Learning Path เรียงตามนี้)"""
    return lessons.reorder()


@app.route("/admin/challenges/<cid>/cover", methods=["PUT"])
@auth.require_admin
def route_admin_set_cover(cid):
    """ตั้ง/ลบรูปปกการ์ดด่าน (เก็บใน DB ผู้เล่นทุกคนเห็นเหมือนกัน)"""
    return challenges_admin.set_cover(cid)


@app.route("/admin/challenges/<cid>", methods=["DELETE"])
@auth.require_admin
def route_admin_delete_challenge(cid):
    """ลบด่านแบบครบ: ถอดสาย (คืน port) + ลบ DB + reload Lab Manager → dynamic_challenges.delete_full"""
    return dynamic_challenges.delete_full(cid)


# ----- Admin: เพิ่มด่านแบบอัปโหลดสคริปต์ (→ dynamic_challenges.py) -----
@app.route("/admin/challenges/upload", methods=["POST"])
@auth.require_admin
def route_admin_upload_challenge():
    return dynamic_challenges.upload()


@app.route("/admin/challenges/build/<build_id>", methods=["GET"])
@auth.require_admin
def route_admin_build_status(build_id):
    return dynamic_challenges.build_status(build_id)


@app.route("/admin/challenges/<cid>/activate", methods=["POST"])
@auth.require_admin
def route_admin_activate_challenge(cid):
    return dynamic_challenges.activate(cid)


@app.route("/admin/challenges/<cid>/rollback", methods=["POST"])
@auth.require_admin
def route_admin_rollback_challenge(cid):
    return dynamic_challenges.rollback(cid)


# ----- Pre-lab gate: คำถามก่อนเข้า lab (→ prelab.py) -----
@app.route("/challenges/<cid>/prelab", methods=["GET"])
@auth.require_auth
def route_prelab(cid):
    """สุ่มคำถาม 1 ข้อของด่านนี้ (ไม่ส่งเฉลย) — ด่านไม่มีคำถามคืน null"""
    return prelab.get_question(cid)


@app.route("/challenges/<cid>/prelab/verify", methods=["POST"])
@auth.require_auth
def route_prelab_verify(cid):
    """ตรวจคำตอบคำถามก่อนเข้า lab"""
    return prelab.verify(cid)


# ==========================================================================
# ระบบแล็บ: 3 route ที่หน้าเล่นด่านเรียก (เริ่ม / ส่ง flag / หยุด)
# Platform เป็นคนกลาง: เช็ก token, เอา user_id จาก token เสมอ, คุย Lab Manager ผ่าน lab_client (พัง -> 502),
# และเป็นที่เดียวที่เขียนแต้มลง MySQL (Lab Manager ไม่มี database)
# ==========================================================================
@app.route("/challenges/<cid>/start", methods=["POST"])
@auth.require_auth
def route_start_lab(cid):
    """ผู้เล่นกด "เริ่มเล่น" -> สร้างห้องใหม่ คืนข้อมูลเข้าห้อง (ไม่ส่ง flag) → lab_client:start_lab"""
    # เช็กเมนูก่อน: ด่านมีจริงและเปิดให้เล่นไหม (ยังไม่แตะ Lab Manager)
    meta = catalog.get(cid)
    if not meta:
        return jsonify({"error": "ไม่พบ challenge นี้"}), 404
    if not meta.get("available"):
        return jsonify({"error": "challenge นี้ยังไม่เปิดให้เล่น"}), 400

    user_id = request.user["user_id"]   # เอาจาก token เสมอ ปลอมเป็นคนอื่นไม่ได้

    try:
        lab = lab_client.start_lab(cid, user_id)
    except lab_client.LabError as e:
        return jsonify({"error": str(e)}), 502   # 502 = ติดต่อ Lab Manager แล้วมีปัญหา

    ports = lab.get("ports", {})
    web_port = ports.get("web")
    term_port = ports.get("term")
    host = os.environ.get("LAB_PUBLIC_HOST", "localhost")

    # *** ไม่ส่ง flag กลับหน้าเว็บ ***: สร้างคำตอบใหม่โดยหยิบเฉพาะช่องที่หน้าเว็บต้องใช้ (ไม่มีช่อง flag)
    # web_url/term_url = ที่อยู่ที่หน้าเว็บเอาไปใส่ iframe ต่อตรงเข้าห้อง
    return jsonify({
        "challenge_id": cid,
        "container_id": lab.get("container_id"),
        "host": host,
        "ports": ports,
        "web_url": f"http://{host}:{web_port}" if web_port else None,
        "term_url": f"http://{host}:{term_port}" if term_port else None,
        "ssh_user": lab.get("ssh_user"),
        "ssh_password": lab.get("ssh_password"),
    }), 201


@app.route("/challenges/<cid>/submit-flag", methods=["POST"])
@auth.require_auth
def route_submit_flag(cid):
    """ผู้เล่นกด "ส่ง flag" -> ให้ Lab Manager ตรวจ ถ้าถูกบันทึกแต้มลง MySQL → lab_client:verify_flag"""
    meta = catalog.get(cid)
    if not meta:
        return jsonify({"error": "ไม่พบ challenge นี้"}), 404

    body = request.get_json(silent=True) or {}
    container_id = (body.get("container_id") or "").strip()
    flag = (body.get("flag") or "").strip()
    if not container_id or not flag:
        return jsonify({"error": "ต้องส่ง container_id และ flag"}), 400

    try:
        correct = lab_client.verify_flag(container_id, flag)
    except lab_client.LabError as e:
        return jsonify({"error": str(e)}), 502

    if not correct:   # ผิด -> 200 (คำขอสำเร็จ แค่คำตอบผิด)
        return jsonify({"correct": False, "message": "flag ไม่ถูกต้อง ลองใหม่"}), 200

    # ถูก -> บันทึก solve + แต้ม; ON DUPLICATE KEY = แก้ซ้ำไม่นับเพิ่ม เก็บของครั้งแรกไว้
    user_id = request.user["user_id"]
    earned = hints.earned_for(cid, user_id)     # 100 - 10 x จำนวนคำใบ้ที่ขอ
    db.execute(   # %s = ช่องให้ MySQL เติมค่าเอง (ไม่ต่อข้อความเอง จึงกัน SQL injection)
        "INSERT INTO challenge_solves (user_id, challenge_id, earned_points) VALUES (%s, %s, %s) "
        "ON DUPLICATE KEY UPDATE solved_at = solved_at",
        (user_id, cid, earned),
    )
    return jsonify({"correct": True, "points": earned, "message": "ยินดีด้วย! แก้สำเร็จ"}), 200


# ----- คำใบ้ (→ hints.py) — เผยทีละขั้น, ขอแล้วลดแต้มตอนแก้สำเร็จ -----
@app.route("/challenges/<cid>/hints", methods=["GET"])
@auth.require_auth
def route_hints_state(cid):
    """สถานะคำใบ้ของด่านนี้ (total, used, cost, คำใบ้ที่ปลดล็อกแล้ว)"""
    return jsonify(hints.get_state(cid, request.user["user_id"])), 200


@app.route("/challenges/<cid>/hints/next", methods=["POST"])
@auth.require_auth
def route_hints_next(cid):
    """ขอคำใบ้ขั้นถัดไป"""
    r = hints.reveal_next(cid, request.user["user_id"])
    if r is None:
        return jsonify({"error": "ไม่มีคำใบ้เพิ่มแล้ว"}), 400
    return jsonify(r), 200


@app.route("/labs/<container_id>/stop", methods=["POST"])
@auth.require_auth
def route_stop_lab(container_id):
    """ผู้เล่นกด "หยุด" -> สั่ง Lab Manager ลบห้อง → lab_client:stop_lab
    หมายเหตุ: ไม่เช็กว่าห้องเป็นของคนที่กด (ข้อจำกัดที่รู้อยู่)
    """
    try:
        lab_client.stop_lab(container_id)
    except lab_client.LabError as e:
        return jsonify({"error": str(e)}), 502
    return jsonify({"status": "stopped", "container_id": container_id}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PLATFORM_PORT", "8001"))
    log.info("Platform backend starting on port %d", port)
    app.run(host="0.0.0.0", port=port, debug=False)
