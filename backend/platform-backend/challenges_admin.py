"""
challenges_admin.py — จัดการคลังด่าน (admin เท่านั้น)

  - list_admin()     : admin — คืนด่านทั้งหมด + ธง playable (มีโค้ด lab ไหม)
  - create()         : admin — เพิ่มด่านใหม่
  - update(cid)      : admin — แก้ด่าน
  - delete(cid)      : admin — ลบด่าน

id ของด่านต้องตรงกับชื่อโฟลเดอร์ challenges/<id> และ whitelist ใน lab-manager
จึงจะเล่นได้จริง (ดู catalog.BUILTIN_PLAYABLE)
"""

import re

from flask import request, jsonify

import db
import catalog

# id อนุญาตเฉพาะ a-z 0-9 และ - (กันอักขระแปลกที่จะไปชนชื่อ container / network)
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")


def _parse_body() -> dict:
    data = request.get_json(silent=True) or {}
    try:
        difficulty = int(data.get("difficulty") or 1)
    except (ValueError, TypeError):
        difficulty = 1
    try:
        sort_order = int(data.get("sort_order") or 0)
    except (ValueError, TypeError):
        sort_order = 0
    return {
        "id": (data.get("id") or "").strip().lower(),
        "title": (data.get("title") or "").strip(),
        "category": (data.get("category") or "").strip(),
        "difficulty": max(1, min(difficulty, 3)),   # บีบให้อยู่ 1-3
        "description": data.get("description") or "",
        "available": bool(data.get("available")),
        "sort_order": sort_order,
        "hints": data.get("hints") or "",           # คำใบ้ 1 บรรทัด/ขั้น
    }


def list_admin():
    """GET /admin/challenges — คืนด่านทั้งหมด (แนบ playable + hints ให้หน้า admin)"""
    # ดึง hints ของทุกด่านมาแปะ (เฉพาะหน้า admin — ไม่หลุดไป endpoint สาธารณะ)
    conn = db.get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id, hints FROM challenges")
        hints_map = {r["id"]: (r.get("hints") or "") for r in cur.fetchall()}
    finally:
        conn.close()

    items = []
    for c in catalog.all_challenges():
        item = dict(c)
        item["playable"] = c["id"] in catalog.BUILTIN_PLAYABLE  # มีโค้ด lab จริงไหม
        item["hints"] = hints_map.get(c["id"], "")
        items.append(item)
    return jsonify({"challenges": items}), 200


def create():
    """POST /admin/challenges (admin) — เพิ่มด่านใหม่"""
    v = _parse_body()
    if not v["id"] or not v["title"] or not v["category"]:
        return jsonify({"error": "ต้องกรอก id, title, category ให้ครบ"}), 400
    if not _ID_RE.match(v["id"]):
        return jsonify({"error": "id ใช้ได้เฉพาะ a-z 0-9 และ - (เช่น sqli-login)"}), 400
    if db.query_one("SELECT id FROM challenges WHERE id = %s", (v["id"],)):
        return jsonify({"error": "id นี้มีอยู่แล้ว"}), 409

    db.execute(
        "INSERT INTO challenges (id, title, category, difficulty, description, available, sort_order, hints) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        (v["id"], v["title"], v["category"], v["difficulty"], v["description"],
         v["available"], v["sort_order"], v["hints"]),
    )
    return jsonify({"message": "เพิ่มด่านแล้ว", "id": v["id"]}), 201


def update(cid):
    """PUT /admin/challenges/<id> (admin) — แก้ด่าน (ไม่เปลี่ยน id)"""
    if not db.query_one("SELECT id FROM challenges WHERE id = %s", (cid,)):
        return jsonify({"error": "ไม่พบด่านนี้"}), 404
    v = _parse_body()
    if not v["title"] or not v["category"]:
        return jsonify({"error": "ต้องกรอก title, category ให้ครบ"}), 400

    db.execute(
        "UPDATE challenges SET title=%s, category=%s, difficulty=%s, description=%s, "
        "available=%s, sort_order=%s, hints=%s WHERE id=%s",
        (v["title"], v["category"], v["difficulty"], v["description"],
         v["available"], v["sort_order"], v["hints"], cid),
    )
    return jsonify({"message": "บันทึกด่านแล้ว"}), 200


def delete(cid):
    """DELETE /admin/challenges/<id> (admin) — ลบด่านออกจากคลัง"""
    db.execute("DELETE FROM challenges WHERE id = %s", (cid,))
    return jsonify({"message": "ลบด่านแล้ว"}), 200
