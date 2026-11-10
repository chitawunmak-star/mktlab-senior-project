"""
catalog.py — แคตตาล็อก challenge (คลังด่าน)

เดิมเก็บเป็น list ในไฟล์นี้ ตอนนี้ย้ายไปเก็บใน DB (ตาราง challenges)
เพื่อให้ admin เพิ่ม/แก้/ลบ ด่านได้จากหน้าเว็บ

ฟังก์ชันหลัก (ส่วนอื่นของ backend เรียกใช้):
  - all_challenges() : list ด่านทั้งหมด (อ่านจาก DB; ถ้า DB ยังไม่มีตาราง -> ใช้ fallback)
  - get(id)          : เมตาดาต้าของด่านเดียว (หรือ None)
  - categories()     : รายชื่อหมวดทั้งหมด (distinct จากคลัง)

หมายเหตุสำคัญ:
  การตั้ง available=True ใน DB ทำให้ปุ่ม "เริ่มเล่น" โผล่ แต่ด่านจะเล่นได้จริง
  ก็ต่อเมื่อมีโค้ด lab ในโฟลเดอร์ challenges/<id> + rebuild image แล้วเท่านั้น
  (Lab Manager มี whitelist ของตัวเอง ถ้า id ไม่มีโค้ด -> start จะ error)
"""

import json

import db

# ด่านที่ "มีโค้ด lab จริง" ในระบบตอนนี้ (ตรงกับ CHALLENGE_PROFILES ใน lab-manager)
# ใช้เตือน admin ว่า id ไหนตั้ง available ได้โดยเล่นได้จริง
BUILTIN_PLAYABLE = {"sqli-login", "suid-privesc", "stored-xss", "idor-files", "cookie-admin", "source-secret", "sqli-union", "mass-assign", "debug-leak", "sudo-misconfig"}

# หมวดพื้นฐาน (ใช้เป็น fallback ตอนนับหมวดใน dashboard ถ้าคลังว่าง)
CATEGORIES = ["SQL Injection", "XSS", "CSRF", "IDOR", "OS / Linux"]

# fallback — ใช้เมื่อ DB ยังไม่มีตาราง challenges (เช่นยังไม่ migrate)
_FALLBACK_CHALLENGES = [
    {"id": "sqli-login", "title": "Login Bypass คลาสสิก", "category": "SQL Injection",
     "difficulty": 1, "description": "ฟอร์ม Login ที่ไม่ได้กรอง input — เจาะเข้าระบบโดยไม่ต้องรู้รหัสผ่าน", "available": True},
    {"id": "suid-privesc", "title": "SUID Privilege Escalation", "category": "OS / Linux",
     "difficulty": 2, "description": "ได้ shell สิทธิ์ต่ำแล้ว ยกระดับเป็น root ผ่าน SUID binary ที่ตั้งค่าพลาด", "available": True},
    {"id": "stored-xss", "title": "เว็บบอร์ด: Stored XSS", "category": "XSS",
     "difficulty": 2, "description": "ฝัง script ผ่านช่องแสดงความคิดเห็น เพื่อขโมย session ของ admin", "available": True},
    {"id": "idor-files", "title": "ใบแจ้งหนี้ของคนอื่น", "category": "IDOR",
     "difficulty": 1, "description": "แก้ไข ID ใน URL เพื่อดูใบแจ้งหนี้ของผู้ใช้คนอื่น", "available": True},
]


def _row_to_meta(r: dict) -> dict:
    """แปลงแถวจาก DB เป็น dict เมตาดาต้าที่ frontend ใช้"""
    return {
        "id": r["id"],
        "title": r["title"],
        "category": r["category"],
        "difficulty": int(r.get("difficulty") or 1),
        "description": r.get("description") or "",
        "available": bool(r.get("available")),
        # รูปปกการ์ด: ส่งแค่ "เวอร์ชัน" (แฮชสั้น) ไม่ส่งตัวรูป เพื่อให้ list เบา
        # frontend เอาไปต่อเป็น <img src="/challenges/<id>/cover?v=<version>"> (ว่าง = ใช้รูปเริ่มต้น)
        "cover_version": r.get("cover_version") or "",
        # "วิธีเล่นด่านนี้" (การ์ดภารกิจบนหน้า lab) — None = ยังไม่ได้เขียน
        "mission": parse_mission(r.get("mission")),
    }


# ช่องของการ์ดภารกิจ (ลำดับ = ลำดับที่แสดง)
MISSION_KEYS = ("goal", "start", "flag", "tools")
MISSION_MAX_CHARS = 500


def parse_mission(raw):
    """แปลงค่า mission จาก DB (JSON string) เป็น dict {goal,start,flag,tools} หรือ None"""
    if not raw:
        return None
    try:
        data = json.loads(raw) if isinstance(raw, str) else raw
    except (ValueError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    out = {k: str(data.get(k) or "").strip() for k in MISSION_KEYS}
    return out if any(out.values()) else None


def normalize_mission(value):
    """รับ mission จากฟอร์ม admin -> JSON string สำหรับเก็บ DB (หรือ None ถ้าว่างทั้งหมด)"""
    if not isinstance(value, dict):
        return None
    out = {k: str(value.get(k) or "").strip()[:MISSION_MAX_CHARS] for k in MISSION_KEYS}
    if not any(out.values()):
        return None
    return json.dumps(out, ensure_ascii=False)


def all_challenges():
    """คืนด่านทั้งหมด (อ่านจาก DB; ถ้าอ่านไม่ได้ -> fallback)"""
    try:
        conn = db.get_conn()
        try:
            cur = conn.cursor(dictionary=True)
            cur.execute(
                "SELECT id, title, category, difficulty, description, available, sort_order, "
                "IF(image_url LIKE 'data:image/%', LEFT(MD5(image_url), 10), '') AS cover_version "
                "FROM challenges ORDER BY sort_order ASC, id ASC"
            )
            rows = cur.fetchall()
            # การ์ดภารกิจ: ดึงแยก เผื่อ DB ยังไม่ได้รัน migrate_mission.sql จะได้ไม่ล้มทั้งคลัง
            try:
                cur.execute("SELECT id, mission FROM challenges")
                missions = {m["id"]: m.get("mission") for m in cur.fetchall()}
            except Exception:
                missions = {}
        finally:
            conn.close()
        if rows:
            for r in rows:
                r["mission"] = missions.get(r["id"])
            return [_row_to_meta(r) for r in rows]
    except Exception:
        # ตาราง challenges ยังไม่มี (ยังไม่ migrate) หรือ DB มีปัญหา -> ใช้ fallback
        pass
    return list(_FALLBACK_CHALLENGES)


def get(challenge_id: str):
    """คืนเมตาดาต้าของด่านตาม id (หรือ None ถ้าไม่มี)"""
    for c in all_challenges():
        if c["id"] == challenge_id:
            return c
    return None


def categories():
    """รายชื่อหมวดทั้งหมด (distinct จากคลัง; fallback = CATEGORIES)"""
    cats = []
    for c in all_challenges():
        if c["category"] and c["category"] not in cats:
            cats.append(c["category"])
    return cats or list(CATEGORIES)


# --------------------------------------------------------------------------
# รูปปกการ์ด (เก็บใน DB คอลัมน์ image_url เป็น data URL แบบ base64)
# --------------------------------------------------------------------------
import base64
import re as _re

# รับเฉพาะรูปที่ระบบย่อให้ (JPEG/PNG/WebP แบบ base64) — กันการยัด HTML/SVG/สคริปต์
_COVER_RE = _re.compile(r"^data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/=]+)$")
COVER_MAX_CHARS = 2_000_000   # ~1.5 MB หลัง decode (ปกติรูปที่ย่อแล้ว ~50-150 KB)


def is_valid_cover(value: str) -> bool:
    return len(value) <= COVER_MAX_CHARS and bool(_COVER_RE.match(value))


def get_cover(challenge_id: str):
    """คืน (bytes, mimetype) ของรูปปกด่าน หรือ None ถ้าไม่มี/รูปเสีย"""
    row = db.query_one("SELECT image_url FROM challenges WHERE id = %s", (challenge_id,))
    value = (row or {}).get("image_url") or ""
    m = _COVER_RE.match(value)
    if not m:
        return None
    try:
        return base64.b64decode(m.group(2)), f"image/{m.group(1)}"
    except Exception:
        return None
