"""
lessons.py — จัดการบทเรียน (Learning Path)

  - get_lessons()   : public  — คืนบทเรียนทั้งหมด (หน้า Learning Path ใช้)
  - create_lesson() : admin    — เพิ่มบทเรียน
  - update_lesson() : admin    — แก้บทเรียน
  - delete_lesson() : admin    — ลบบทเรียน

how_steps เก็บใน DB เป็นข้อความ "1 ขั้นตอนต่อ 1 บรรทัด" -> แตกเป็น list ตอนส่งออก
"""

import secrets

from flask import request, jsonify

import db


def _esc(s: str) -> str:
    """escape อักขระพิเศษของ HTML กัน inject ตอนสร้างเนื้อหา"""
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def structured_to_html(row: dict) -> str:
    """
    สร้างเนื้อหา HTML จากฟิลด์เก่า (what/why/how_steps/payload/defend)
    ใช้ตอน backfill บทเรียนเดิมให้มี body และตอน fallback ให้ frontend
    (รูปแบบตรงกับ editor TipTap: <p>/<h2>/<ol>/<pre><code>)
    """
    parts: list[str] = []

    def para(t: str) -> str:
        return "<p>" + _esc(t.strip()).replace("\n", "<br>") + "</p>"

    what = (row.get("what") or "").strip()
    why = (row.get("why") or "").strip()
    steps = [s for s in (row.get("how_steps") or "").split("\n") if s.strip()]
    payload = (row.get("payload") or "").strip()
    defend = (row.get("defend") or "").strip()

    if what:
        parts.append(para(what))
    if why:
        parts.append("<h2>ทำไมถึงเกิดช่องโหว่นี้</h2>")
        parts.append(para(why))
    if steps:
        items = "".join("<li>" + _esc(s) + "</li>" for s in steps)
        parts.append("<h2>วิธีลงมือทำ</h2>")
        parts.append("<ol>" + items + "</ol>")
    if payload:
        parts.append("<h2>ตัวอย่าง payload</h2>")
        parts.append("<pre><code>" + _esc(payload) + "</code></pre>")
    if defend:
        parts.append("<h2>ป้องกันยังไง</h2>")
        parts.append(para(defend))

    return "".join(parts)


def _row_to_lesson(row: dict) -> dict:
    """แปลงแถวจาก DB เป็นรูปแบบที่ frontend ใช้ (แตก how_steps เป็น list)"""
    steps = [s for s in (row.get("how_steps") or "").split("\n") if s.strip()]
    # ถ้ามี body (HTML) ใช้เลย; ถ้าว่างสังเคราะห์จากฟิลด์เก่าให้ frontend
    body = (row.get("body") or "").strip()
    if not body:
        body = structured_to_html(row)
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
        "body": body,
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
        "body": data.get("body") or "",
        "challenge_id": (data.get("challenge_id") or "").strip() or None,
        "sort_order": sort_order,
    }


def create_lesson():
    """POST /admin/lessons (admin) — เพิ่มบทเรียนใหม่"""
    v = _parse_body()
    if not v["title"]:
        return jsonify({"error": "ต้องกรอกชื่อบทเรียน (title)"}), 400
    if not v["slug"]:  # กันพลาด: ถ้า frontend ไม่ได้ส่ง slug มา สร้างให้เอง
        v["slug"] = "lesson-" + secrets.token_hex(4)
    if db.query_one("SELECT id FROM lessons WHERE slug = %s", (v["slug"],)):
        return jsonify({"error": "slug นี้มีอยู่แล้ว"}), 409

    if v["sort_order"] <= 0:  # ไม่ได้ระบุลำดับ -> ต่อท้ายสุด
        v["sort_order"] = db.next_sort_order("lessons")
    new_id = db.execute(
        "INSERT INTO lessons "
        "(slug,title,category,difficulty,what,why,how_steps,payload,defend,body,challenge_id,sort_order) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (v["slug"], v["title"], v["category"], v["difficulty"], v["what"], v["why"],
         v["how_steps"], v["payload"], v["defend"], v["body"], v["challenge_id"], v["sort_order"]),
    )
    return jsonify({"message": "เพิ่มบทเรียนแล้ว", "id": new_id}), 201


def update_lesson(lesson_id):
    """PUT /admin/lessons/<id> (admin) — แก้บทเรียน"""
    if not db.query_one("SELECT id FROM lessons WHERE id = %s", (lesson_id,)):
        return jsonify({"error": "ไม่พบบทเรียนนี้"}), 404
    v = _parse_body()
    if not v["title"]:
        return jsonify({"error": "ต้องกรอกชื่อบทเรียน (title)"}), 400
    if not v["slug"]:  # กันพลาด: เก็บ slug เดิมไว้ ไม่ให้ว่าง
        existing = db.query_one("SELECT slug FROM lessons WHERE id = %s", (lesson_id,))
        v["slug"] = (existing or {}).get("slug") or ("lesson-" + secrets.token_hex(4))
    # กัน slug ซ้ำกับบทอื่น
    if db.query_one("SELECT id FROM lessons WHERE slug = %s AND id <> %s", (v["slug"], lesson_id)):
        return jsonify({"error": "slug นี้ถูกใช้โดยบทเรียนอื่นแล้ว"}), 409

    db.execute(
        "UPDATE lessons SET slug=%s,title=%s,category=%s,difficulty=%s,what=%s,why=%s,"
        "how_steps=%s,payload=%s,defend=%s,body=%s,challenge_id=%s,sort_order=%s WHERE id=%s",
        (v["slug"], v["title"], v["category"], v["difficulty"], v["what"], v["why"],
         v["how_steps"], v["payload"], v["defend"], v["body"], v["challenge_id"], v["sort_order"], lesson_id),
    )
    return jsonify({"message": "บันทึกบทเรียนแล้ว"}), 200


def delete_lesson(lesson_id):
    """DELETE /admin/lessons/<id> (admin) — ลบบทเรียน"""
    db.execute("DELETE FROM lessons WHERE id = %s", (lesson_id,))
    return jsonify({"message": "ลบบทเรียนแล้ว"}), 200


MAX_REORDER = 1000


def _reorder(table: str, ids):
    """ตั้ง sort_order = 1, 2, 3, ... ตามลำดับ ids ที่ส่งมา (ใช้ร่วมกันทั้งด่านและบทเรียน)"""
    if not isinstance(ids, list) or not ids or len(ids) > MAX_REORDER:
        return jsonify({"error": "ต้องส่ง ids เป็นรายการเรียงตามลำดับที่ต้องการ"}), 400
    if len(set(map(str, ids))) != len(ids):
        return jsonify({"error": "ids ซ้ำกัน"}), 400
    db.execute_many(
        f"UPDATE {table} SET sort_order = %s WHERE id = %s",
        [(i + 1, x) for i, x in enumerate(ids)],
    )
    return jsonify({"message": "บันทึกลำดับแล้ว"}), 200


def reorder():
    """PUT /admin/reorder/lessons (admin) — body {"ids": [3, 1, 2, ...]} (id บทเรียน)"""
    data = request.get_json(silent=True) or {}
    ids = data.get("ids")
    if isinstance(ids, list) and not all(isinstance(x, int) and not isinstance(x, bool) for x in ids):
        return jsonify({"error": "id บทเรียนไม่ถูกต้อง"}), 400
    return _reorder("lessons", ids)
