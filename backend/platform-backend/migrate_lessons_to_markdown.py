"""
migrate_lessons_to_markdown.py — แปลงบทเรียนเดิมให้มี body (Markdown)

ใช้ครั้งเดียวสำหรับ DB ที่มีบทเรียนอยู่แล้ว (ช่อง what/why/how_steps/payload/defend)
แต่ยังไม่มี body — สคริปต์จะสังเคราะห์ Markdown จากฟิลด์เก่าแล้วเติมลง body ให้

ก่อนรัน: ต้องรัน migrate_lesson_body.sql (เพิ่มคอลัมน์ body) มาก่อน
วิธีรัน (ในโฟลเดอร์ platform-backend):
    python migrate_lessons_to_markdown.py

ปลอดภัยที่จะรันซ้ำ — จะแตะเฉพาะบทที่ body ยังว่างเท่านั้น (บทที่แก้ผ่าน editor แล้วไม่โดนทับ)
"""

import db
from lessons import structured_to_markdown


def main():
    conn = db.get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT id, slug, what, why, how_steps, payload, defend, body FROM lessons"
        )
        rows = cur.fetchall()
    finally:
        conn.close()

    updated = 0
    skipped = 0
    for r in rows:
        # แตะเฉพาะบทที่ยังไม่มี body (กันทับเนื้อหาที่แก้ผ่าน editor แล้ว)
        if (r.get("body") or "").strip():
            skipped += 1
            continue
        body = structured_to_markdown(r)
        if not body.strip():
            skipped += 1
            continue
        db.execute("UPDATE lessons SET body = %s WHERE id = %s", (body, r["id"]))
        updated += 1
        print(f"  OK  backfilled body for '{r['slug']}'")

    print(f"Done - updated {updated} lesson(s), skipped {skipped} (already had body / empty)")


if __name__ == "__main__":
    main()
