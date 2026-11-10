"""
Challenge: ค้นหาสินค้า — UNION-based SQL Injection (ความยาก: กลาง)
ช่องโหว่: ช่องค้นหาเอาคำที่ผู้ใช้พิมพ์ไปต่อเป็น SQL ตรงๆ และแสดงผลลัพธ์กลับมาบนหน้า
          -> ใช้ UNION SELECT ดึงข้อมูลจากตารางอื่น (ตารางลับที่เก็บ flag) มาแสดงปนกับสินค้า

ขั้นที่ผู้เล่นต้องคิดเอง:
  1. หาว่าช่องค้นหามี SQLi (ใส่ ' แล้วเห็น error)
  2. หาจำนวนคอลัมน์ของคิวรีเดิม (3 คอลัมน์) — UNION ต้องมีจำนวนคอลัมน์เท่ากัน
  3. หาชื่อตารางจาก sqlite_master แล้วดึง flag ออกมา
"""

import os
import sqlite3
from flask import Flask, request, render_template_string

app = Flask(__name__)
FLAG = os.environ.get("CHALLENGE_FLAG", "FLAG{un10n_s3l3ct_dump5_3v3ryth1ng}")

PRODUCTS = [
    ("คีย์บอร์ดเกมมิ่ง RGB", 1290, "อุปกรณ์คอมพิวเตอร์"),
    ("เมาส์ไร้สาย", 590, "อุปกรณ์คอมพิวเตอร์"),
    ("หูฟังครอบหู", 1890, "เครื่องเสียง"),
    ("ลำโพงบลูทูธ", 990, "เครื่องเสียง"),
    ("สาย USB-C 1 เมตร", 149, "สายและอะแดปเตอร์"),
    ("แฟลชไดรฟ์ 64GB", 259, "อุปกรณ์จัดเก็บข้อมูล"),
    ("จอมอนิเตอร์ 24 นิ้ว", 4590, "อุปกรณ์คอมพิวเตอร์"),
    ("แผ่นรองเมาส์", 199, "อุปกรณ์คอมพิวเตอร์"),
]


def get_db():
    """ฐานข้อมูลอยู่ในหน่วยความจำ สร้างใหม่ทุกคำขอ (ผู้เล่นทำข้อมูลพังถาวรไม่ได้)"""
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE products (name TEXT, price INTEGER, category TEXT)")
    db.executemany("INSERT INTO products VALUES (?, ?, ?)", PRODUCTS)
    # ตารางลับที่หน้าเว็บไม่เคยแสดง — เป้าหมายของผู้เล่น
    db.execute("CREATE TABLE staff_notes (id INTEGER, author TEXT, note TEXT)")
    db.executemany(
        "INSERT INTO staff_notes VALUES (?, ?, ?)",
        [
            (1, "manager", "อย่าลืมเช็กสต็อกทุกวันศุกร์"),
            (2, "admin", FLAG),
            (3, "intern", "รหัส Wi-Fi ร้านเปลี่ยนแล้วนะ"),
        ],
    )
    return db


PAGE = """
<!doctype html><html lang="th"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GadgetShop — ค้นหาสินค้า</title>
<style>
 body{font-family:system-ui,sans-serif;background:#F2F4F1;color:#1C1A16;max-width:760px;margin:0 auto;padding:24px}
 h1{color:#842E2E;margin-bottom:4px}
 .sub{opacity:.7;margin-top:0}
 form{display:flex;gap:8px;margin:18px 0}
 input{flex:1;padding:10px 12px;border:1px solid #BEBEBE;border-radius:8px;font-size:15px}
 button{background:#0B7A72;color:#fff;border:0;border-radius:8px;padding:10px 18px;font-weight:bold;cursor:pointer}
 table{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden}
 th,td{text-align:left;padding:10px 12px;border-bottom:1px solid #eee}
 th{background:#31302E;color:#F2F4F1}
 .err{background:#2a1414;color:#ffb3b3;border-radius:8px;padding:12px;font-family:monospace;white-space:pre-wrap}
 .muted{opacity:.6;font-size:13px}
</style></head><body>
<h1>🛒 GadgetShop</h1>
<p class="sub">ค้นหาสินค้าในร้านของเรา</p>
<form method="get" action="/">
  <input name="q" value="{{ q }}" placeholder="พิมพ์ชื่อสินค้า เช่น เมาส์">
  <button>ค้นหา</button>
</form>
{% if error %}
  <div class="err">เกิดข้อผิดพลาดของฐานข้อมูล:
{{ error }}</div>
{% else %}
  <p class="muted">พบ {{ rows|length }} รายการ</p>
  <table>
    <tr><th>สินค้า</th><th>ราคา (บาท)</th><th>หมวด</th></tr>
    {% for r in rows %}<tr><td>{{ r[0] }}</td><td>{{ r[1] }}</td><td>{{ r[2] }}</td></tr>{% endfor %}
  </table>
{% endif %}
</body></html>
"""


@app.route("/")
def index():
    q = request.args.get("q", "")
    # *** ช่องโหว่: ต่อสตริงคำค้นเข้า SQL ตรงๆ (ควรใช้ parameter: WHERE name LIKE ?) ***
    sql = "SELECT name, price, category FROM products WHERE name LIKE '%" + q + "%'"
    rows, error = [], ""
    db = get_db()
    try:
        rows = db.execute(sql).fetchall()
    except sqlite3.Error as e:
        error = str(e)   # แสดง error ให้เห็น = ช่วยให้ผู้เล่นรู้ว่ามี SQLi (ตั้งใจให้เป็นด่านเรียนรู้)
    finally:
        db.close()
    return render_template_string(PAGE, q=q, rows=rows, error=error)


@app.route("/healthz")
def healthz():
    return {"status": "ok"}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5005)
