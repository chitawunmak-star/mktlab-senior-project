"""
export_challenges.py — ดึงคลังด่านจาก DB ปัจจุบัน เขียนลง challenges_seed_data.py

ใช้ทำให้ด่านที่เพิ่มผ่านหน้า Admin กลายเป็น "ด่านถาวร" ของโปรเจค:
    1. เพิ่ม/แก้ด่านผ่านหน้า Admin จนพอใจ
    2. python export_challenges.py        <- ดึงจาก DB -> เขียนทับ challenges_seed_data.py
    3. git add challenges_seed_data.py && git commit -m "add challenge" && git push

เครื่องอื่น: git pull แล้ว python seed_challenges.py -> DB ได้ด่านครบเท่ากัน

หมายเหตุ: นี่ export แค่ "ข้อมูลด่าน" (ชื่อ/หมวด/ฯลฯ) ส่วน "โค้ดด่าน"
(โฟลเดอร์ challenges/<id>/) ต้อง commit แยกตามปกติ แล้ว rebuild image
"""

from pathlib import Path

import db

OUT = Path(__file__).resolve().parent / "challenges_seed_data.py"

HEADER = '''"""
challenges_seed_data.py — ข้อมูลคลังด่านตั้งต้นของโปรเจค (ติดไป git ได้)

*** ไฟล์นี้ auto-generated โดย export_challenges.py — อย่าแก้ด้วยมือ ***
เพิ่ม/แก้ด่านผ่านหน้า Admin แล้วรัน:  python export_challenges.py
จากนั้น commit ไฟล์นี้ขึ้น git  (เครื่องอื่นรัน python seed_challenges.py เพื่อ sync)

(id, title, category, difficulty, description, available, sort_order)
"""

CHALLENGES = [
'''


def main():
    conn = db.get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT id, title, category, difficulty, description, available, sort_order "
            "FROM challenges ORDER BY sort_order ASC, id ASC"
        )
        rows = cur.fetchall()
    finally:
        conn.close()

    if not rows:
        print("⚠️ ไม่พบด่านใน DB เลย — ยกเลิก (ไม่เขียนทับไฟล์)")
        return

    parts = [HEADER]
    for r in rows:
        tup = (
            r["id"],
            r["title"],
            r["category"],
            int(r["difficulty"] or 1),
            r["description"] or "",
            bool(r["available"]),
            int(r["sort_order"] or 0),
        )
        # repr() สร้าง literal Python ที่ปลอดภัย (escape quote/ไทยให้อัตโนมัติ)
        parts.append("    " + repr(tup) + ",\n")
    parts.append("]\n")

    OUT.write_text("".join(parts), encoding="utf-8")
    print(f"✓ เขียน {len(rows)} ด่านลง {OUT.name} แล้ว")
    print("  ขั้นต่อไป: git add challenges_seed_data.py && git commit && git push")


if __name__ == "__main__":
    main()
