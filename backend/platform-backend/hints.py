"""
hints.py — ระบบคำใบ้ (เผยทีละขั้นจากฝั่ง server) + คิดแต้มที่ถูกหัก

กติกา:
  - แต่ละด่านมีคำใบ้สูงสุด 3 ขั้น (เก็บใน challenges.hints — 1 บรรทัด/ขั้น)
  - ขอคำใบ้ 1 ขั้น = หัก 10 แต้ม "จากรางวัลของด่านนั้น"
  - แต้มพื้นฐานทุกด่าน = 100
  - คำใบ้ขั้นที่ยังไม่ขอ "จะไม่ถูกส่งมา frontend" (กันแอบดู) — เผยทีละขั้น

หมายเหตุ: ไม่คิดแต้มตอนขอคำใบ้ แต่ไปลดรางวัลตอนแก้ด่านสำเร็จ (earned_for)
"""

import db

BASE_POINTS = 100   # แต้มเต็มต่อด่าน
HINT_COST = 10      # ขอคำใบ้ 1 ขั้น = -10
MAX_HINTS = 3       # คำใบ้สูงสุดต่อด่าน


def _hint_list(cid: str) -> list:
    """อ่านคำใบ้ของด่านจาก DB -> list (ตัดบรรทัดว่าง, สูงสุด 3 ขั้น)"""
    row = db.query_one("SELECT hints FROM challenges WHERE id = %s", (cid,))
    raw = (row or {}).get("hints") or ""
    items = [h.strip() for h in raw.split("\n") if h.strip()]
    return items[:MAX_HINTS]


def used_for(cid: str, user_id) -> int:
    """ผู้ใช้คนนี้ขอคำใบ้ของด่านนี้ไปแล้วกี่ขั้น"""
    row = db.query_one(
        "SELECT hints_used FROM hint_usage WHERE user_id = %s AND challenge_id = %s",
        (user_id, cid),
    )
    return int((row or {}).get("hints_used") or 0)


def get_state(cid: str, user_id) -> dict:
    """สถานะคำใบ้ของด่านนี้สำหรับผู้ใช้ (ส่งเฉพาะคำใบ้ที่ 'ขอแล้ว')"""
    hints = _hint_list(cid)
    used = min(used_for(cid, user_id), len(hints))
    return {
        "total": len(hints),
        "used": used,
        "cost": HINT_COST,
        "revealed": hints[:used],   # คำใบ้ที่ปลดล็อกแล้วเท่านั้น
    }


def reveal_next(cid: str, user_id):
    """ขอคำใบ้ขั้นถัดไป -> คืนคำใบ้ 1 ขั้น (None ถ้าไม่มีเพิ่มแล้ว)"""
    hints = _hint_list(cid)
    used = used_for(cid, user_id)
    if used >= len(hints):
        return None
    new_used = used + 1
    db.execute(
        "INSERT INTO hint_usage (user_id, challenge_id, hints_used) VALUES (%s, %s, %s) "
        "ON DUPLICATE KEY UPDATE hints_used = VALUES(hints_used)",
        (user_id, cid, new_used),
    )
    return {
        "total": len(hints),
        "used": new_used,
        "cost": HINT_COST,
        "hint": hints[new_used - 1],
    }


def earned_for(cid: str, user_id) -> int:
    """แต้มที่จะได้ตอนแก้ด่านนี้สำเร็จ = 100 - 10 x (จำนวนคำใบ้ที่ขอ) (ไม่ต่ำกว่า 0)"""
    used = used_for(cid, user_id)
    return max(0, BASE_POINTS - HINT_COST * used)
