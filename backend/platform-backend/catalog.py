"""
catalog.py — แคตตาล็อก challenge (source of truth ฝั่ง backend)

รวมข้อมูล "เมตาดาต้า" ของทุก challenge ไว้ที่เดียว (id, ชื่อ, หมวด, ความยาก)
ใช้ร่วมกันทั้ง dashboard และ challenge list

*** ต้องตรงกับ docs/API-CONTRACT.md ***
ถ้าเพิ่ม/แก้ challenge ให้แก้ที่นี่ + อัปเดต API-CONTRACT แล้วบอกทีม frontend
"""

# หมวดทั้งหมดที่ระบบรองรับ (ใช้นับ "เคลียร์กี่หมวด" ใน dashboard)
CATEGORIES = ["SQL Injection", "XSS", "CSRF", "IDOR", "OS / Linux"]

# รายการ challenge ทั้งหมด
CHALLENGES = [
    {
        "id": "sqli-login",
        "title": "Login Bypass คลาสสิก",
        "category": "SQL Injection",
        "difficulty": 1,
        "description": "ฟอร์ม Login ที่ไม่ได้กรอง input — เจาะเข้าระบบโดยไม่ต้องรู้รหัสผ่าน",
        "available": True,   # พร้อมเล่นจริง (backend สร้าง lab ได้)
    },
    {
        "id": "suid-privesc",
        "title": "SUID Privilege Escalation",
        "category": "OS / Linux",
        "difficulty": 2,
        "description": "ได้ shell สิทธิ์ต่ำแล้ว ยกระดับเป็น root ผ่าน SUID binary ที่ตั้งค่าพลาด",
        "available": True,
    },
    {
        "id": "stored-xss",
        "title": "เว็บบอร์ด: Stored XSS",
        "category": "XSS",
        "difficulty": 2,
        "description": "ฝัง script ผ่านช่องแสดงความคิดเห็น เพื่อขโมย session ของ admin",
        "available": True,   # พร้อมเล่นจริง (backend สร้าง lab ได้)
    },
    {
        "id": "idor-files",
        "title": "ใบแจ้งหนี้ของคนอื่น",
        "category": "IDOR",
        "difficulty": 1,
        "description": "แก้ไข ID ใน URL เพื่อดูใบแจ้งหนี้ของผู้ใช้คนอื่น",
        "available": True,   # พร้อมเล่นจริง (backend สร้าง lab ได้)
    },
]

# dict สำหรับ lookup เร็วๆ ด้วย id
BY_ID = {c["id"]: c for c in CHALLENGES}


def get(challenge_id: str):
    """คืนเมตาดาต้าของ challenge ตาม id (หรือ None ถ้าไม่มี)"""
    return BY_ID.get(challenge_id)
