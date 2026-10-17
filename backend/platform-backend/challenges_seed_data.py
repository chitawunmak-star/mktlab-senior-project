"""
challenges_seed_data.py — ข้อมูลคลังด่านตั้งต้นของโปรเจค (ติดไป git ได้)

ไฟล์นี้ถูกสร้าง/อัปเดตโดย export_challenges.py — ปกติไม่ต้องแก้ด้วยมือ
ขั้นตอนทำให้ด่านเป็น "ด่านถาวร":
    1. เพิ่ม/แก้ด่านผ่านหน้า Admin (ลง DB เครื่องตัวเอง)
    2. python export_challenges.py   -> อัปเดตไฟล์นี้จาก DB
    3. git add + commit + push        -> ด่านกลายเป็นของโปรเจค
    4. เครื่องอื่น: git pull แล้ว python seed_challenges.py -> ได้ด่านครบ

(id, title, category, difficulty, description, available, sort_order)
"""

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
