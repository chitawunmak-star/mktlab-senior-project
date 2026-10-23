"""
export_lessons.py — ดึงบทเรียนจาก DB ปัจจุบัน เขียนลง lessons_seed_data.py

ใช้ทำให้บทเรียนที่เพิ่มผ่านหน้า Admin กลายเป็น "บทเรียนถาวร" ของโปรเจค:
    1. เพิ่ม/แก้บทเรียนผ่านหน้า Admin จนพอใจ
    2. python export_lessons.py        <- ดึงจาก DB -> เขียนทับ lessons_seed_data.py
    3. git add lessons_seed_data.py && git commit -m "add lesson" && git push

เครื่องอื่น: git pull แล้ว python seed_lessons.py -> DB ได้บทเรียนครบเท่ากัน
"""

from pathlib import Path

import db

OUT = Path(__file__).resolve().parent / "lessons_seed_data.py"

HEADER = '''"""
lessons_seed_data.py — ข้อมูลบทเรียนตั้งต้นของโปรเจค (ติดไป git ได้)

*** ไฟล์นี้ auto-generated โดย export_lessons.py — อย่าแก้ด้วยมือ ***
เพิ่ม/แก้บทเรียนผ่านหน้า Admin แล้วรัน:  python export_lessons.py
จากนั้น commit ไฟล์นี้ขึ้น git  (เครื่องอื่นรัน python seed_lessons.py เพื่อ sync)

(slug, title, category, difficulty, what, why, how_steps, payload, defend, body, challenge_id, sort_order)
"""

LESSONS = [
'''


def main():
    conn = db.get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT slug, title, category, difficulty, what, why, how_steps, payload, "
            "defend, body, challenge_id, sort_order FROM lessons ORDER BY sort_order ASC, id ASC"
        )
        rows = cur.fetchall()
    finally:
        conn.close()

    if not rows:
        print("[WARN] no lessons found in DB - aborting (file not overwritten)")
        return

    parts = [HEADER]
    for r in rows:
        tup = (
            r["slug"],
            r["title"],
            r["category"],
            r.get("difficulty") or "",
            r.get("what") or "",
            r.get("why") or "",
            r.get("how_steps") or "",
            r.get("payload") or "",
            r.get("defend") or "",
            r.get("body") or "",
            r.get("challenge_id") or None,
            int(r.get("sort_order") or 0),
        )
        parts.append("    " + repr(tup) + ",\n")
    parts.append("]\n")

    OUT.write_text("".join(parts), encoding="utf-8")
    print(f"OK - wrote {len(rows)} lessons to {OUT.name}")
    print("  Next: git add lessons_seed_data.py && git commit && git push")


if __name__ == "__main__":
    main()
