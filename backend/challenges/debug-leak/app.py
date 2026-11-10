"""
Challenge: หน้า Error เผยความลับ — Information Disclosure ผ่าน Debug Mode (ความยาก: ง่าย)
ช่องโหว่: เว็บเปิดโหมด debug ทิ้งไว้บนเครื่องจริง พอเกิด error จะโชว์รายละเอียดภายในทั้งหมด
          (traceback + ค่าตั้งของระบบ) ซึ่งมี ADMIN_TOKEN ปนอยู่
          -> เอา token ไปเปิด /internal/admin?token=... แล้วเห็น flag
"""

import os
import secrets
import traceback
from flask import Flask, request, render_template_string, abort

app = Flask(__name__)
FLAG = os.environ.get("CHALLENGE_FLAG", "FLAG{d3bug_m0d3_l34ks_s3cr3ts}")
ADMIN_TOKEN = secrets.token_hex(12)  # สุ่มใหม่ทุกครั้งที่ lab เริ่ม — เดาไม่ได้ ต้องหาจากหน้า error

CONFIG = {
    "APP_ENV": "production",
    "DEBUG": True,                       # <- ต้นเหตุ: ลืมปิด debug บนเครื่องจริง
    "DATABASE_URL": "mysql://shop_app:Sh0pP@ss2026@db.internal:3306/orders",
    "ADMIN_TOKEN": ADMIN_TOKEN,
    "ADMIN_PANEL": "/internal/admin?token=<ADMIN_TOKEN>",
}

ORDERS = {
    1001: ("กล่องพัสดุ 3 ชิ้น", "จัดส่งแล้ว", "2026-11-02"),
    1002: ("หูฟังไร้สาย", "กำลังแพ็กสินค้า", "2026-11-08"),
    1003: ("สาย HDMI 2 เมตร", "รอชำระเงิน", "2026-11-10"),
}

PAGE = """
<!doctype html><html lang="th"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>QuickShip — ติดตามคำสั่งซื้อ</title>
<style>
 body{font-family:system-ui,sans-serif;background:#F2F4F1;color:#1C1A16;max-width:640px;margin:0 auto;padding:24px}
 h1{color:#0B7A72}
 .box{background:#fff;border-radius:12px;padding:18px;margin-top:16px;box-shadow:0 1px 4px #0001}
 form{display:flex;gap:8px}
 input{flex:1;padding:10px;border:1px solid #BEBEBE;border-radius:8px;font-size:15px}
 button{background:#0B7A72;color:#fff;border:0;border-radius:8px;padding:10px 18px;font-weight:bold;cursor:pointer}
 .muted{opacity:.6;font-size:13px}
</style></head><body>
<h1>📦 QuickShip</h1>
<div class="box">
  <form method="get" action="/order">
    <input name="id" placeholder="หมายเลขคำสั่งซื้อ เช่น 1001">
    <button>ติดตาม</button>
  </form>
  <p class="muted">ตัวอย่าง: <a href="/order?id=1001">/order?id=1001</a></p>
</div>
{% if order %}
<div class="box">
  <p><b>คำสั่งซื้อ #{{ oid }}</b></p>
  <p>สินค้า: {{ order[0] }}<br>สถานะ: {{ order[1] }}<br>อัปเดตล่าสุด: {{ order[2] }}</p>
</div>
{% endif %}
</body></html>
"""

DEBUG_PAGE = """
<!doctype html><html><head><meta charset="utf-8"><title>{{ etype }} // Debug</title>
<style>
 body{font-family:monospace;background:#fff;color:#222;margin:0}
 .head{background:#c0392b;color:#fff;padding:16px 20px}
 .head h1{margin:0;font-size:20px}
 .sec{padding:12px 20px}
 pre{background:#f6f6f6;border:1px solid #ddd;padding:12px;overflow:auto}
 table{border-collapse:collapse}td{border:1px solid #ddd;padding:4px 10px;vertical-align:top}
</style></head><body>
<div class="head"><h1>{{ etype }}: {{ emsg }}</h1><div>DEBUG = True · ห้ามเปิดโหมดนี้บนเครื่องจริง</div></div>
<div class="sec"><h3>Traceback (most recent call last)</h3><pre>{{ tb }}</pre></div>
<div class="sec"><h3>Request</h3><table>
<tr><td>Method</td><td>{{ method }}</td></tr><tr><td>Path</td><td>{{ path }}</td></tr><tr><td>Args</td><td>{{ args }}</td></tr></table></div>
<div class="sec"><h3>Application config</h3><table>
{% for k, v in config.items() %}<tr><td>{{ k }}</td><td>{{ v }}</td></tr>{% endfor %}</table></div>
</body></html>
"""


@app.route("/")
def index():
    return render_template_string(PAGE)


@app.route("/order")
def order():
    raw = request.args.get("id", "")
    oid = int(raw)                 # <- ใส่ค่าที่ไม่ใช่ตัวเลข = ValueError (ไม่ได้ดัก error)
    return render_template_string(PAGE, order=ORDERS.get(oid), oid=oid)


@app.route("/internal/admin")
def internal_admin():
    if request.args.get("token") != ADMIN_TOKEN:
        abort(403)
    return (
        "<body style='font-family:system-ui;background:#1C1A16;color:#F2F4F1;padding:24px'>"
        "<h1 style='color:#FFB020'>🛠️ Internal Admin</h1>"
        f"<p style='color:#86efac;font-weight:bold'>{FLAG}</p></body>"
    )


@app.errorhandler(Exception)
def debug_error(e):
    # *** ช่องโหว่: แสดงรายละเอียดภายในทั้งหมดเมื่อเกิด error (ควรแสดงแค่ "เกิดข้อผิดพลาด") ***
    from werkzeug.exceptions import HTTPException
    if isinstance(e, HTTPException):
        return e  # 403 / 404 ปกติ ไม่ใช่ error ของโปรแกรม
    return render_template_string(
        DEBUG_PAGE,
        etype=type(e).__name__, emsg=str(e), tb=traceback.format_exc(),
        method=request.method, path=request.path, args=dict(request.args), config=CONFIG,
    ), 500


@app.route("/healthz")
def healthz():
    return {"status": "ok"}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5007)
