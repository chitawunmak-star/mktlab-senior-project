"""
dashboard.py — ข้อมูลสรุปสำหรับหน้า Dashboard (ต้อง login)

รวมทุกอย่างที่หน้า dashboard ต้องใช้ไว้ใน endpoint เดียว (GET /dashboard):
  - ชื่อ user
  - จำนวนด่านที่ผ่าน
  - จำนวนหมวดที่เคลียร์ครบ / หมวดทั้งหมด
  - วันที่ใช้งานล่าสุด + streak (เล่นต่อเนื่องกี่วัน)
  - รายการ challenge ล่าสุดที่เล่น (คลังด่าน)

คำนวณจากข้อมูลจริงในตาราง challenge_solves + แคตตาล็อก (catalog.py)
"""

import datetime
from collections import defaultdict

from flask import request, jsonify

import db
import catalog


def _compute_streak(solve_dates: set) -> int:
    """
    นับ 'เล่นต่อเนื่องกี่วัน' จากชุดวันที่ที่เคยแก้โจทย์สำเร็จ
    นับถอยหลังจากวันนี้ (หรือเมื่อวาน) ว่ามีกิจกรรมติดกันกี่วัน
    """
    if not solve_dates:
        return 0
    today = datetime.date.today()
    # ถ้าวันนี้ยังไม่เล่น แต่เมื่อวานเล่น ก็เริ่มนับจากเมื่อวาน
    if today in solve_dates:
        cursor = today
    elif (today - datetime.timedelta(days=1)) in solve_dates:
        cursor = today - datetime.timedelta(days=1)
    else:
        return 0
    streak = 0
    while cursor in solve_dates:
        streak += 1
        cursor -= datetime.timedelta(days=1)
    return streak


def get_dashboard():
    """GET /dashboard — คืนข้อมูลสรุปทั้งหมดของ user ที่ login อยู่"""
    uid = request.user["user_id"]
    username = request.user["username"]
    # ดึงชื่อที่โชว์ (display_name) + รูปโปรไฟล์ จาก DB (ไม่มีก็ใช้ username)
    prof = db.query_one(
        "SELECT display_name, avatar FROM users WHERE id = %s", (uid,)
    ) or {}
    display_name = prof.get("display_name") or username
    avatar = prof.get("avatar")

    # ---- ดึงรายการที่ user แก้สำเร็จทั้งหมด (challenge_id + วันที่) ----
    conn = db.get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT challenge_id, solved_at, earned_points FROM challenge_solves "
            "WHERE user_id = %s ORDER BY solved_at DESC",
            (uid,),
        )
        solves = cur.fetchall()
    finally:
        conn.close()

    solved_ids = [s["challenge_id"] for s in solves]
    solved_set = set(solved_ids)

    # ---- นับด่านที่ผ่าน ----
    solved_count = len(solved_set)

    # ---- คะแนนรวม = ผลรวมแต้มที่ได้จากทุกด่านที่แก้สำเร็จ ----
    total_score = sum(int(s.get("earned_points") or 0) for s in solves)

    # ---- นับหมวดที่เคลียร์ครบ ----
    # จับคู่ challenge -> หมวด จากแคตตาล็อก แล้วดูว่าแต่ละหมวดแก้ครบทุกด่านไหม
    by_category = defaultdict(list)       # หมวด -> [challenge_id ทั้งหมดในหมวด]
    for c in catalog.all_challenges():
        by_category[c["category"]].append(c["id"])

    categories_cleared = 0
    for cat, ids in by_category.items():
        if ids and all(cid in solved_set for cid in ids):
            categories_cleared += 1
    categories_total = len(catalog.categories())

    # ---- ใช้งานล่าสุด + streak ----
    solve_dates = {s["solved_at"].date() for s in solves if s.get("solved_at")}
    last_active = max(solve_dates).isoformat() if solve_dates else None
    streak_days = _compute_streak(solve_dates)

    # ---- รายการ challenge ล่าสุด (คลังด่าน - แท็บล่าสุด) ----
    recent = []
    for s in solves[:5]:  # เอา 5 อันล่าสุด
        meta = catalog.get(s["challenge_id"])
        if meta:
            recent.append({
                "id": meta["id"],
                "title": meta["title"],
                "description": meta["description"],
                "category": meta["category"],
                "cover_version": meta.get("cover_version", ""),
                "solved_at": s["solved_at"].isoformat() if s.get("solved_at") else None,
            })

    return jsonify({
        "user": {"username": username, "display_name": display_name, "avatar": avatar},
        "stats": {
            "solved_count": solved_count,
            "categories_cleared": categories_cleared,
            "categories_total": categories_total,
            "last_active": last_active,      # เช่น "2026-10-16" หรือ null ถ้ายังไม่เคยเล่น
            "streak_days": streak_days,
            "total_score": total_score,      # คะแนนรวม (หลังหักคำใบ้)
        },
        "recent_challenges": recent,
        # แท็บ "บันทึก" (bookmark) ยังไม่มีระบบ — คืน [] ไว้ก่อน (future feature)
        "saved_challenges": [],
    }), 200
