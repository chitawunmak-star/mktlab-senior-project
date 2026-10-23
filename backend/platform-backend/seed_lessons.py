"""
seed_lessons.py — ใส่บทเรียนจาก lessons_seed_data.py ลงตาราง lessons

รันหลังสร้างตาราง lessons (หรือหลัง git pull ที่มีบทเรียนใหม่):
    python seed_lessons.py

ปลอดภัยที่จะรันซ้ำ (ON DUPLICATE KEY UPDATE ตาม slug — รันอีกทีจะอัปเดตให้ตรงไฟล์)
ข้อมูลบทเรียนอยู่ในไฟล์ lessons_seed_data.py (อัปเดตด้วย export_lessons.py)
"""

import db
from lessons_seed_data import LESSONS


def main():
    sql = (
        "INSERT INTO lessons "
        "(slug, title, category, difficulty, what, why, how_steps, payload, defend, body, challenge_id, sort_order) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
        "ON DUPLICATE KEY UPDATE "
        "title=VALUES(title), category=VALUES(category), difficulty=VALUES(difficulty), "
        "what=VALUES(what), why=VALUES(why), how_steps=VALUES(how_steps), "
        "payload=VALUES(payload), defend=VALUES(defend), body=VALUES(body), "
        "challenge_id=VALUES(challenge_id), sort_order=VALUES(sort_order)"
    )
    for row in LESSONS:
        db.execute(sql, row)
    print(f"Done - inserted/updated {len(LESSONS)} lessons into the lessons table")


if __name__ == "__main__":
    main()
