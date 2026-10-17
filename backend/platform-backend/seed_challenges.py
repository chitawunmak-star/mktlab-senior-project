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
    "(id, title, category, difficulty, description, available, sort_order) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s) "
    "ON DUPLICATE KEY UPDATE "
    "title=VALUES(title), category=VALUES(category), difficulty=VALUES(difficulty), "
    "description=VALUES(description), available=VALUES(available), sort_order=VALUES(sort_order)"
)


def main():
    for row in CHALLENGES:
        db.execute(SQL, row)
        print(f"  seeded: {row[0]}")
    print(f"เสร็จแล้ว — ใส่ {len(CHALLENGES)} ด่านลงตาราง challenges")


if __name__ == "__main__":
    main()
