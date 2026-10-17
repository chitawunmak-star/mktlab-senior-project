"""
seed_challenges.py — ใส่ด่านจาก challenges_seed_data.py ลงตาราง challenges

รันหลังสร้างตาราง challenges (หรือหลัง git pull ที่มีด่านใหม่):
    python seed_challenges.py

ปลอดภัยที่จะรันซ้ำ (ON DUPLICATE KEY UPDATE ตาม id — รันอีกทีจะอัปเดตให้ตรงไฟล์)
ข้อมูลด่านอยู่ในไฟล์ challenges_seed_data.py (อัปเดตด้วย export_challenges.py)
"""

import db
from challenges_seed_data import CHALLENGES

SQL = (
    "INSERT INTO challenges "
    "(id, title, category, difficulty, description, available, sort_order, image_url) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
    "ON DUPLICATE KEY UPDATE "
    "title=VALUES(title), category=VALUES(category), difficulty=VALUES(difficulty), "
    "description=VALUES(description), available=VALUES(available), sort_order=VALUES(sort_order), "
    "image_url=VALUES(image_url)"
)


def main():
    for row in CHALLENGES:
        # รองรับไฟล์เก่าที่ยังไม่มี image_url (7 ช่อง) -> เติม "" ให้ครบ 8 ช่อง
        row = tuple(row) + ("",) * (8 - len(row))
        db.execute(SQL, row)
        print(f"  seeded: {row[0]}")
    print(f"Done - inserted/updated {len(CHALLENGES)} challenges into the challenges table")


if __name__ == "__main__":
    main()
