"""
app.py — Platform Backend (Flask)

จุดเริ่มของ backend ฝั่ง Platform — รวม routes ทั้งหมด
ตอนนี้มีแค่ auth (register/login/me) ส่วนอื่น (บทเรียน, challenge list,
สร้าง lab token) จะเพิ่มทีหลัง

รัน: python app.py   ->   http://localhost:8001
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


# ----- บันทึก log ทุก request (ยกเว้น preflight OPTIONS) -----
@app.after_request
def log_request(resp):
    if request.method != "OPTIONS":
        log.info("%s %s -> %s", request.method, request.path, resp.status_code)
    return resp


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


@app.route("/auth/profile", methods=["PUT"])
@auth.require_auth
def route_update_profile():
    return auth.update_profile()


@app.route("/auth/change-password", methods=["POST"])
@auth.require_auth
def route_change_password():
    return auth.change_password()


# ----- Dashboard -----
@app.route("/dashboard", methods=["GET"])
@auth.require_auth
def route_dashboard():
    return dashboard.get_dashboard()


# ----- Challenge list (เผื่อหน้า challenges ใช้) -----
@app.route("/challenges", methods=["GET"])
def route_challenges():
    """รายการ challenge ทั้งหมด (เมตาดาต้าจากแคตตาล็อก)"""
    return jsonify({"challenges": catalog.all_challenges()}), 200


@app.route("/challenges/<cid>/cover", methods=["GET"])
def route_challenge_cover(cid):
    """รูปปกการ์ดด่าน (public — ใช้ใน <img> ซึ่งแนบ token ไม่ได้)
    URL มี ?v=<เวอร์ชัน> เปลี่ยนทุกครั้งที่เปลี่ยนรูป จึงให้เบราว์เซอร์ cache ได้นาน"""
    found = catalog.get_cover(cid)
    if not found:
        return jsonify({"error": "ด่านนี้ไม่มีรูปปก"}), 404
    data, mimetype = found
    resp = Response(data, mimetype=mimetype)
    resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


# ----- Lessons (Learning Path) -----
@app.route("/lessons", methods=["GET"])
def route_lessons():
    """บทเรียนทั้งหมด (public — หน้า Learning Path ใช้)"""
    return lessons.get_lessons()


# ----- Admin: จัดการบทเรียน (ต้องเป็น admin) -----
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


# ----- Admin: จัดการคลังด่าน (challenges) -----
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
    """ตั้ง/ลบรูปปกการ์ดด่าน (เก็บใน DB -> ผู้เล่นทุกคนเห็นรูปเดียวกัน)"""
    return challenges_admin.set_cover(cid)


@app.route("/admin/challenges/<cid>", methods=["DELETE"])
@auth.require_admin
def route_admin_delete_challenge(cid):
    # ลบแบบครบ: ถอดสาย (คืน port) + ลบ DB + reload Lab Manager
    return dynamic_challenges.delete_full(cid)


# ----- Admin: เพิ่มด่านแบบอัปโหลดสคริปต์ (build เข้า image) -----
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


# ==========================================================================
# Lab — เริ่มเล่น / ส่ง flag / หยุด lab
# frontend คุยกับ endpoint พวกนี้ แล้ว Platform ไปเรียก Lab Manager ให้
# ==========================================================================


# ----- Pre-lab gate: คำถามก่อนเข้า lab -----
@app.route("/challenges/<cid>/prelab", methods=["GET"])
@auth.require_auth
def route_prelab(cid):
    """สุ่มคำถาม 1 ข้อของด่านนี้ (ไม่ส่งเฉลย) — ถ้าด่านไม่มีคำถามคืน null"""
    return prelab.get_question(cid)


@app.route("/challenges/<cid>/prelab/verify", methods=["POST"])
@auth.require_auth
def route_prelab_verify(cid):
    """ตรวจคำตอบคำถามก่อนเข้า lab"""
    return prelab.verify(cid)


# ==========================================================================
# ระบบแล็บ: 3 route ที่หน้าเล่นด่านเรียก (เริ่มเล่น / ส่ง flag / หยุด)
#
# หลักการ: Platform เป็นคนกลางระหว่างหน้าเว็บกับ Lab Manager
#   - @auth.require_auth เช็ก token ก่อนทุก route (ไม่ได้ login -> 401)
#   - user_id เอาจาก token เสมอ (request.user) ไม่เชื่อค่าที่หน้าเว็บส่งมา
#   - คุยกับ Lab Manager ผ่าน lab_client.py ถ้าพัง -> 502
#   - Platform เป็นที่เดียวที่เขียนแต้มลง MySQL (Lab Manager ไม่รู้จัก database)
# ==========================================================================
@app.route("/challenges/<cid>/start", methods=["POST"])
@auth.require_auth
def route_start_lab(cid):
    """ผู้เล่นกด "เริ่มเล่น" -> สร้างห้องใหม่ แล้วคืนข้อมูลสำหรับเข้าห้อง (ไม่ส่ง flag)

    cid มาจาก URL เช่น POST /challenges/sqli-login/start -> cid = "sqli-login"
    """
    # เช็กเมนูก่อน: ด่านนี้มีจริงไหม และเปิดให้เล่นหรือยัง (ยังไม่ได้แตะ Lab Manager)
    meta = catalog.get(cid)
    if not meta:
        return jsonify({"error": "ไม่พบ challenge นี้"}), 404
    if not meta.get("available"):
        return jsonify({"error": "challenge นี้ยังไม่เปิดให้เล่น"}), 400

    # user_id มาจาก token ที่ require_auth ตรวจแล้ว ผู้เล่นปลอมเป็นคนอื่นไม่ได้
    user_id = request.user["user_id"]

    # โทรหา Lab Manager ให้สร้างห้อง ถ้าพัง lab_client จะขว้าง LabError มา -> ตอบ 502
    try:
        lab = lab_client.start_lab(cid, user_id)
    except lab_client.LabError as e:
        # 502 = Platform ติดต่อ Lab Manager แล้วมีปัญหา
        return jsonify({"error": str(e)}), 502

    # หยิบพอร์ตที่ Docker สุ่มให้ (ด่านที่ไม่มีหน้าเว็บ web_port จะเป็น None)
    ports = lab.get("ports", {})
    web_port = ports.get("web")
    term_port = ports.get("term")
    # host ตอน dev คือ localhost (ตอนขึ้น server จริงค่อยเปลี่ยนเป็นโดเมน)
    host = os.environ.get("LAB_PUBLIC_HOST", "localhost")

    # *** สำคัญ: ไม่ส่ง flag กลับไปที่หน้าเว็บเด็ดขาด ***
    #   lab มี flag อยู่ แต่เราสร้างคำตอบใหม่โดยหยิบเฉพาะช่องที่หน้าเว็บต้องใช้
    #   ไม่มีบรรทัดไหนหยิบ lab["flag"] -> flag ไม่ไปถึงเบราว์เซอร์ (กด F12 ก็ไม่เห็น)
    #   web_url / term_url = ที่อยู่ที่หน้าเว็บเอาไปใส่ iframe เพื่อต่อตรงเข้าห้อง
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
    """ผู้เล่นกด "ส่ง flag" -> ให้ Lab Manager ตรวจ ถ้าถูกบันทึกแต้มลง MySQL"""
    meta = catalog.get(cid)
    if not meta:
        return jsonify({"error": "ไม่พบ challenge นี้"}), 404

    # เปิดข้อมูลที่หน้าเว็บส่งมา: เลขห้อง + flag ที่ผู้เล่นพิมพ์ (ขาดอันไหน -> 400)
    body = request.get_json(silent=True) or {}
    container_id = (body.get("container_id") or "").strip()
    flag = (body.get("flag") or "").strip()
    if not container_id or not flag:
        return jsonify({"error": "ต้องส่ง container_id และ flag"}), 400

    # Platform ไม่รู้เฉลย ต้องถาม Lab Manager ซึ่งเทียบกับป้าย flag ของห้อง
    try:
        correct = lab_client.verify_flag(container_id, flag)
    except lab_client.LabError as e:
        return jsonify({"error": str(e)}), 502

    # ผิด -> ตอบรหัส 200 (คำขอสำเร็จ แค่คำตอบผิด) หน้าเว็บอ่านช่อง correct เอง
    if not correct:
        return jsonify({"correct": False, "message": "flag ไม่ถูกต้อง ลองใหม่"}), 200

    # flag ถูก -> บันทึก solve + แต้มที่ได้ (100 - 10 x จำนวนคำใบ้ที่ขอ)
    # ON DUPLICATE KEY = แก้ซ้ำไม่นับเพิ่ม เก็บแต้ม+เวลาของครั้งแรกไว้
    user_id = request.user["user_id"]
    earned = hints.earned_for(cid, user_id)     # 100 - 10 x จำนวนคำใบ้ที่ขอ (ดู hints.py)
    # %s = ช่องว่างที่ MySQL เติมค่าให้เอง (ไม่ต่อข้อความเอง จึงกัน SQL injection)
    db.execute(
        "INSERT INTO challenge_solves (user_id, challenge_id, earned_points) VALUES (%s, %s, %s) "
        "ON DUPLICATE KEY UPDATE solved_at = solved_at",
        (user_id, cid, earned),
    )
    return jsonify({"correct": True, "points": earned, "message": "ยินดีด้วย! แก้สำเร็จ"}), 200


# ----- คำใบ้ (hint) — เผยทีละขั้น, ขอแล้วลดแต้มตอนแก้สำเร็จ -----
@app.route("/challenges/<cid>/hints", methods=["GET"])
@auth.require_auth
def route_hints_state(cid):
    """สถานะคำใบ้ของด่านนี้ (total, used, cost, คำใบ้ที่ปลดล็อกแล้ว)"""
    return jsonify(hints.get_state(cid, request.user["user_id"])), 200


@app.route("/challenges/<cid>/hints/next", methods=["POST"])
@auth.require_auth
def route_hints_next(cid):
    """ขอคำใบ้ขั้นถัดไป (คืนคำใบ้ 1 ขั้น)"""
    r = hints.reveal_next(cid, request.user["user_id"])
    if r is None:
        return jsonify({"error": "ไม่มีคำใบ้เพิ่มแล้ว"}), 400
    return jsonify(r), 200


@app.route("/labs/<container_id>/stop", methods=["POST"])
@auth.require_auth
def route_stop_lab(container_id):
    """ผู้เล่นกด "หยุด" -> สั่ง Lab Manager ลบห้อง

    container_id มาจาก URL เช่น POST /labs/a1b2c3d4e5f6/stop
    หมายเหตุ: ไม่ได้เช็กว่าห้องนี้เป็นของคนที่กด (ข้อจำกัดที่รู้อยู่ ดูเอกสารประกอบ)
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
