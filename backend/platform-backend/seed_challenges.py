"""
seed_challenges.py — ใส่ด่านตั้งต้น 4 ด่านลงตาราง challenges

รันครั้งเดียวหลังสร้างตาราง challenges:
    python seed_challenges.py

ปลอดภัยที่จะรันซ้ำ (ON DUPLICATE KEY UPDATE ตาม id — รันอีกทีจะอัปเดตให้ตรง)
"""

import db

# (id, title, category, difficulty, description, available, sort_order)
CHALLENGES = [
    ("sqli-login", "Login Bypass คลาสสิก", "SQL Injection", 1,
     "ฟอร์ม Login ที่ไม่ได้กรอง input — เจาะเข้าระบบโดยไม่ต้องรู้รหัสผ่าน", True, 1),
    ("suid-privesc", "SUID Privilege Escalation", "OS / Linux", 2,
     "ได้ shell สิทธิ์ต่ำแล้ว ยกระดับเป็น root ผ่าน SUID binary ที่ตั้งค่าพลาด", True, 2),
    ("stored-xss", "เว็บบอร์ด: Stored XSS", "XSS", 2,
     "ฝัง script ผ่านช่องแสดงความคิดเห็น เพื่อขโมย session ของ admin", True, 3),
    ("idor-files", "ใบแจ้งหนี้ของคนอื่น", "IDOR", 1,
     "แก้ไข ID ใน URL เพื่อดูใบแจ้งหนี้ของผู้ใช้คนอื่น", True, 4),
]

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
