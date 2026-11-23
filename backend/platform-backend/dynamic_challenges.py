"""
dynamic_challenges.py — admin อัปโหลดสคริปต์เพื่อ "เพิ่มด่านแบบ build เข้า image" (admin เท่านั้น)

flow (วิธีที่ 1 — build เข้า image):
  1. upload()        : รับไฟล์ app.py -> เขียนลง challenges/<id>/ + ต่อสาย 4 ไฟล์
                       -> เพิ่มแถว DB (available=false) -> สั่ง Lab Manager build -> คืน build_id
  2. build_status()  : frontend ถามสถานะ build เป็นระยะ (proxy ไป Lab Manager)
  3. activate()      : build สำเร็จ -> เปิดให้เล่น (available=true)
  4. rollback()      : build ล้ม -> ถอดสาย + ลบแถว DB (ระบบกลับมาสะอาด)

*** หมายเหตุความปลอดภัย: ตามที่ทีมตกลง — อนุญาตให้ admin อัปโค้ดที่รันได้จริง
    โค้ดยังรันใน Docker container (แยกต่อผู้เล่น) เหมือนแลบปกติ แต่ "ไม่" ได้ review
    ก่อนรัน เขียน scope ข้อนี้ลงเล่มได้ ***
"""

import os
import sys

from flask import request, jsonify

import json

import catalog
import db
import lab_client

# ให้ import challenge_scaffold (อยู่ในโฟลเดอร์ backend แม่) ได้
_BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BACKEND not in sys.path:
    sys.path.insert(0, _BACKEND)
import challenge_scaffold as scaffold   # noqa: E402


def _clamp_difficulty(raw) -> int:
    try:
        return max(1, min(int(raw or 1), 3))
    except (ValueError, TypeError):
        return 1


def upload():
    """POST /admin/challenges/upload (multipart) — อัปโหลดสคริปต์แล้วสั่ง build"""
    f = request.form
    cid = (f.get("id") or "").strip().lower()
    title = (f.get("title") or "").strip()
    category = (f.get("category") or "").strip()
    difficulty = _clamp_difficulty(f.get("difficulty"))
    description = f.get("description") or ""
    hints_text = f.get("hints") or ""
    # การ์ด "วิธีเล่นด่านนี้" — frontend ส่งมาเป็น JSON string {goal,start,flag,tools}
    try:
        mission_raw = json.loads(f.get("mission") or "{}")
    except (ValueError, TypeError):
        mission_raw = {}
    mission_json = catalog.normalize_mission(mission_raw)
    try:
        port = int(f.get("port") or 0)
    except (ValueError, TypeError):
        port = 0

    # ---- ตรวจ input ----
    if not cid or not title:
        return jsonify({"error": "ต้องกรอก id และ title ให้ครบ"}), 400
    if not scaffold.ID_RE.match(cid):
        return jsonify({"error": "id ใช้ได้เฉพาะ a-z 0-9 และ - (เช่น csrf-demo)"}), 400
    if db.query_one("SELECT id FROM challenges WHERE id = %s", (cid,)):
        return jsonify({"error": "id นี้มีอยู่แล้ว"}), 409

    up = request.files.get("app_file")
    if not up or not up.filename:
        return jsonify({"error": "ต้องแนบไฟล์ app.py"}), 400
    app_code = up.read().decode("utf-8", errors="replace")
    if not app_code.strip():
        return jsonify({"error": "ไฟล์ app.py ว่างเปล่า"}), 400

    req_up = request.files.get("req_file")
    requirements = req_up.read().decode("utf-8", errors="replace") if (req_up and req_up.filename) else None

    # ---- 1) ต่อสายเข้าระบบ (เขียนไฟล์ + wire) ----
    try:
        res = scaffold.scaffold_challenge( //ขียน app.py ลง backend/challenges/<id>/
            cid, port=port, title=title, category=category,
            app_code=app_code, requirements=requirements,
        )
    except scaffold.ScaffoldError as e:
        return jsonify({"error": str(e)}), 400

    # ---- 2) เพิ่มแถว DB (ยังไม่เปิดให้เล่นจนกว่า build เสร็จ) ----
    try:
        db.execute(
            "INSERT INTO challenges (id, title, category, difficulty, description, available, sort_order, hints, mission) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (cid, title, category, difficulty, description, False,
             db.next_sort_order("challenges"), hints_text, mission_json),   # ด่านใหม่ไปต่อท้ายสุด
        )
    except Exception as e:
        scaffold.unscaffold_challenge(cid)   # rollback การต่อสาย
        return jsonify({"error": f"บันทึกลงฐานข้อมูลไม่สำเร็จ: {e}"}), 500

    # ---- 3) สั่ง Lab Manager build image ใหม่ (background) ----
    try:
        build_id = lab_client.build_image()
    except lab_client.LabError as e:
        # build สั่งไม่ได้ -> rollback ทั้งหมด
        scaffold.unscaffold_challenge(cid)
        db.execute("DELETE FROM challenges WHERE id = %s", (cid,))
        return jsonify({"error": str(e)}), 502

    return jsonify({
        "message": "อัปโหลดแล้ว กำลัง build...",
        "id": cid, "port": res["port"], "build_id": build_id,
    }), 202


def build_status(build_id):
    """GET /admin/challenges/build/<build_id> — proxy สถานะ build จาก Lab Manager"""
    try:
        return jsonify(lab_client.build_status(build_id)), 200
    except lab_client.LabError as e:
        return jsonify({"error": str(e)}), 502


def activate(cid):
    """POST /admin/challenges/<id>/activate — build สำเร็จแล้ว เปิดให้เล่น"""
    if not db.query_one("SELECT id FROM challenges WHERE id = %s", (cid,)):
        return jsonify({"error": "ไม่พบด่านนี้"}), 404
    db.execute("UPDATE challenges SET available = TRUE WHERE id = %s", (cid,))
    return jsonify({"message": "เปิดให้เล่นแล้ว"}), 200


def delete_full(cid):
    """
    DELETE /admin/challenges/<id> — ลบด่านแบบครบ (เหมือน remove_challenge.py)
      - ถอดสาย: ลบโฟลเดอร์ + เอา port/profile/supervisord/Dockerfile ออก -> คืน port
      - ลบแถวใน DB
      - reload Lab Manager ให้เห็น port ที่คืนมา (best-effort)
    ปลอดภัยถ้าด่านไม่มีไฟล์ scaffold อยู่แล้ว (unscaffold รันซ้ำได้)
    """
    cid = (cid or "").strip().lower()
    try:
        if scaffold.ID_RE.match(cid):
            scaffold.unscaffold_challenge(cid)   # ถอดสาย + คืน port
    except scaffold.ScaffoldError:
        pass  # ไม่มีไฟล์ให้ถอดก็ไม่เป็นไร ลบ DB ต่อได้
    db.execute("DELETE FROM challenges WHERE id = %s", (cid,))
    lab_client.reload_config()                   # best-effort
    return jsonify({"message": "ลบด่านแล้ว (ถอดโค้ด + คืน port)"}), 200


def rollback(cid):
    """POST /admin/challenges/<id>/rollback — build ล้ม: ถอดสาย + ลบแถว DB"""
    cid = (cid or "").strip().lower()
    if not scaffold.ID_RE.match(cid):
        return jsonify({"error": "id ไม่ถูกต้อง"}), 400
    try:
        scaffold.unscaffold_challenge(cid)
    except scaffold.ScaffoldError as e:
        return jsonify({"error": str(e)}), 400
    db.execute("DELETE FROM challenges WHERE id = %s", (cid,))
    return jsonify({"message": "ถอดด่านออกแล้ว (rollback)"}), 200
