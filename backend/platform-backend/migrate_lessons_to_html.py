"""
migrate_lessons_to_html.py — แปลงบทเรียนเดิมให้ body เป็น HTML (สำหรับ editor แบบ Medium)

ใช้ครั้งเดียวสำหรับ DB ที่มีบทเรียนเดิม (ช่อง what/why/how_steps/payload/defend)
สคริปต์จะสร้าง HTML จากฟิลด์เก่า แล้วเขียนลง body ให้ (editor TipTap อ่าน HTML)

ก่อนรัน: ต้องมีคอลัมน์ body แล้ว (รัน migrate_lesson_body.sql มาก่อน)
วิธีรัน (ในโฟลเดอร์ platform-backend):
    python migrate_lessons_to_html.py

หมายเหตุ: จะเขียน body ใหม่เฉพาะบทที่ "ยังมีฟิลด์เก่า" (what/why/... ไม่ว่าง) เท่านั้น
         บทที่สร้างใหม่ผ่าน editor (ฟิลด์เก่าว่าง, body เป็น HTML อยู่แล้ว) จะไม่ถูกแตะ
         รันซ้ำได้ปลอดภัย
"""

import db
from lessons import structured_to_html


def main():
    conn = db.get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT id, slug, what, why, how_steps, payload, defend FROM lessons"
        )
        rows = cur.fetchall()
    finally:
        conn.close()

    updated = 0
    skipped = 0
    for r in rows:
        html = structured_to_html(r)
        if not html.strip():
            # บทที่ไม่มีฟิลด์เก่า (สร้างใหม่ผ่าน editor) — ไม่แตะ
            skipped += 1
            continue
        db.execute("UPDATE lessons SET body = %s WHERE id = %s", (html, r["id"]))
        updated += 1
        print(f"  OK  wrote HTML body for '{r['slug']}'")

    print(f"Done - updated {updated} lesson(s), skipped {skipped} (no legacy fields)")


if __name__ == "__main__":
    main()
