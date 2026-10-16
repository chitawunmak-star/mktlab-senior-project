"""
lessons.py — จัดการบทเรียน (Learning Path)

  - get_lessons()   : public  — คืนบทเรียนทั้งหมด (หน้า Learning Path ใช้)
  - create_lesson() : admin    — เพิ่มบทเรียน
  - update_lesson() : admin    — แก้บทเรียน
  - delete_lesson() : admin    — ลบบทเรียน

how_steps เก็บใน DB เป็นข้อความ "1 ขั้นตอนต่อ 1 บรรทัด" -> แตกเป็น list ตอนส่งออก
"""

from flask import request, jsonify

import db


def _row_to_lesson(row: dict) -> dict:
    """แปลงแถวจาก DB เป็นรูปแบบที่ frontend ใช้ (แตก how_steps เป็น list)"""
    steps = [s for s in (row.get("how_steps") or "").split("\n") if s.strip()]
    return {
        "id": row["id"],
        "slug": row["slug"],
        "title": row["title"],
        "category": row["category"],
        "difficulty": row.get("difficulty") or "",
        "what": row.get("what") or "",
        "why": row.get("why") or "",
        "how": steps,
        "payload": row.get("payload") or "",
        "defend": row.get("defend") or "",
        "challenge_id": row.get("challenge_id") or None,
        "sort_order": row.get("sort_order") or 0,
    }


def get_lessons():
    """GET /lessons — บทเรียนทั้งหมด เรียงตาม sort_order"""
    conn = db.get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM lessons ORDER BY sort_order ASC, id ASC")
        rows = cur.fetchall()
    finally:
        conn.close()
    return jsonify({"lessons": [_row_to_lesson(r) for r in rows]}), 200


def _parse_body() -> dict:
    """อ่าน body จาก request + เตรียมค่า (how รับได้ทั้ง list และ string)"""
    data = request.get_json(silent=True) or {}
    how = data.get("how", "")
    if isinstance(how, list):
        how = "\n".join(str(s) for s in how)
    try:
        sort_order = int(data.get("sort_order") or 0)
    except (ValueError, TypeError):
        sort_order = 0
    return {
        "slug": (data.get("slug") or "").strip(),
        "title": (data.get("title") or "").strip(),
        "category": (data.get("category") or "").strip(),
        "difficulty": (data.get("difficulty") or "").strip(),
        "what": data.get("what") or "",
        "why": data.get("why") or "",
        "how_steps": how,
        "payload": data.get("payload") or "",
        "defend": data.get("defend") or "",
        "challenge_id": (data.get("challenge_id") or "").strip() or None,
        "sort_order": sort_order,
    }


def create_lesson():
    """POST /admin/lessons (admin) — เพิ่มบทเรียนใหม่"""
    v = _parse_body()
    if not v["slug"] or not v["title"] or not v["category"]:
        return jsonify({"error": "ต้องกรอก slug, title, category ให้ครบ"}), 400
    if db.query_one("SELECT id FROM lessons WHERE slug = %s", (v["slug"],)):
        return jsonify({"error": "slug นี้มีอยู่แล้ว"}), 409

    new_id = db.execute(
        "INSERT INTO lessons "
        "(slug,title,category,difficulty,what,why,how_steps,payload,defend,challenge_id,sort_order) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (v["slug"], v["title"], v["category"], v["difficulty"], v["what"], v["why"],
         v["how_steps"], v["payload"], v["defend"], v["challenge_id"], v["sort_order"]),
    )
    return jsonify({"message": "เพิ่มบทเรียนแล้ว", "id": new_id}), 201


def update_lesson(lesson_id):
    """PUT /admin/lessons/<id> (admin) — แก้บทเรียน"""
    if not db.query_one("SELECT id FROM lessons WHERE id = %s", (lesson_id,)):
        return jsonify({"error": "ไม่พบบทเรียนนี้"}), 404
    v = _parse_body()
    if not v["slug"] or not v["title"] or not v["category"]:
        return jsonify({"error": "ต้องกรอก slug, title, category ให้ครบ"}), 400
    # กัน slug ซ้ำกับบทอื่น
    if db.query_one("SELECT id FROM lessons WHERE slug = %s AND id <> %s", (v["slug"], lesson_id)):
        return jsonify({"error": "slug นี้ถูกใช้โดยบทเรียนอื่นแล้ว"}), 409

    db.execute(
        "UPDATE lessons SET slug=%s,title=%s,category=%s,difficulty=%s,what=%s,why=%s,"
        "how_steps=%s,payload=%s,defend=%s,challenge_id=%s,sort_order=%s WHERE id=%s",
        (v["slug"], v["title"], v["category"], v["difficulty"], v["what"], v["why"],
         v["how_steps"], v["payload"], v["defend"], v["challenge_id"], v["sort_order"], lesson_id),
    )
    return jsonify({"message": "บันทึกบทเรียนแล้ว"}), 200


def delete_lesson(lesson_id):
    """DELETE /admin/lessons/<id> (admin) — ลบบทเรียน"""
    db.execute("DELETE FROM lessons WHERE id = %s", (lesson_id,))
    return jsonify({"message": "ลบบทเรียนแล้ว"}), 200
