"""
Challenge: IDOR — ใบแจ้งหนี้ของคนอื่น (ความยาก: Easy)
ช่องโหว่: Insecure Direct Object Reference (IDOR)
          /invoice/<id> ไม่เช็คว่า "ใบแจ้งหนี้นี้เป็นของ user ที่ login อยู่ไหม"
          -> เปลี่ยนเลข id ใน URL ก็ดูใบแจ้งหนี้ของคนอื่นได้ (รวมถึงของ admin)

จุดประสงค์ทางการศึกษา:
  ผู้เรียน login เป็น user ธรรมดา (id 1004) ดูใบแจ้งหนี้ตัวเองได้ที่ /invoice/1004
  แต่เพราะระบบไม่ตรวจสิทธิ์ ลองเปลี่ยนเลขเป็น id อื่น (เช่น 1) ก็เห็นใบของ admin
  ซึ่งมี flag อยู่ -> เรียนรู้ว่า "อย่าเชื่อ input จาก client ในการควบคุมการเข้าถึง"

หมายเหตุด้านความปลอดภัยของตัวแล็บเอง (ไม่ใช่ช่องโหว่ที่ต้องการให้เจาะ):
  - รันด้วย non-root user (กำหนดใน Dockerfile)
  - ข้อมูลอยู่ในหน่วยความจำเท่านั้น (ไม่มี DB ภายนอก)
  - FLAG มาจาก environment variable (สุ่มต่อ instance ได้ รองรับ multi-tenant)
"""

import os
from flask import Flask, request, render_template_string, abort

app = Flask(__name__)

# FLAG override ได้ผ่าน env var เพื่อให้แต่ละ instance มี flag ไม่ซ้ำ
FLAG = os.environ.get("CHALLENGE_FLAG", "FLAG{1d0r_just_ch4ng3_th3_numb3r}")

# user ที่ "login อยู่" ตอนนี้ (ด่านนี้สมมติ login ให้แล้ว)
CURRENT_USER_ID = 1004
CURRENT_USER_NAME = "alice"

# คลังใบแจ้งหนี้ (เก็บในหน่วยความจำ)
#   - ใบของ admin (id 1) มี flag อยู่ในช่อง note ลับ
#   - id เรียงแบบเดาง่าย (ชวนให้ลองเปลี่ยนเลข) = หัวใจของ IDOR
INVOICES = {
    1: {
        "owner": "admin",
        "amount": "—",
        "item": "ระบบภายใน (internal)",
        "secret_note": f"🔒 CONFIDENTIAL — flag ของระบบ: {FLAG}",
    },
    1001: {
        "owner": "bob",
        "amount": "1,200",
        "item": "ค่าบริการรายเดือน",
        "secret_note": "",
    },
    1004: {
        "owner": "alice",
        "amount": "850",
        "item": "ค่าสมาชิกรายปี",
        "secret_note": "",
    },
    1005: {
        "owner": "carol",
        "amount": "3,400",
        "item": "ค่าอุปกรณ์เครือข่าย",
        "secret_note": "",
    },
}


PAGE = """
<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Billing Portal</title>
  <style>
    body { font-family: system-ui, sans-serif; background:#1C1A16; color:#F2F4F1;
           max-width:640px; margin:0 auto; padding:24px; }
    h1 { color:#FFB020; }
    .me { background:#31302E; border-left:4px solid #0B7A72; padding:10px 14px;
          border-radius:8px; font-size:14px; margin-bottom:18px; }
    .jump { background:#31302E; padding:14px; border-radius:12px; margin-bottom:22px; }
    .jump input { background:#BEBEBE; color:#1C1A16; border:none; border-radius:6px;
                  padding:8px; font-weight:bold; width:120px; }
    .jump button { background:#0B7A72; color:#F2F4F1; border:none; border-radius:6px;
                   padding:9px 16px; font-weight:bold; cursor:pointer; }
    .invoice { background:#31302E; border-radius:12px; padding:18px; }
    .invoice .num { color:#FFB020; font-weight:bold; font-size:18px; }
    .row { margin:8px 0; }
    .label { color:#F2F4F1; opacity:.6; font-size:13px; }
    .secret { background:#2a1414; border:1px solid #842E2E; border-radius:8px;
              padding:10px 12px; margin-top:12px; color:#ffb3b3; font-weight:bold; }
    .notfound { color:#FFB020; font-weight:bold; }
    code { background:#1C1A16; padding:2px 6px; border-radius:4px; }
  </style>
</head>
<body>
  <h1>🧾 Billing Portal</h1>
  <div class="me">
    ล็อกอินในฐานะ <b>{{ me_name }}</b> (user #{{ me_id }}) —
    ใบแจ้งหนี้ของคุณคือเลข <code>/invoice/{{ me_id }}</code>
  </div>

  <div class="jump">
    <form method="GET" action="/go">
      ดูใบแจ้งหนี้เลขที่:
      <input name="id" type="number" value="{{ view_id }}" required>
      <button type="submit">ดู</button>
    </form>
    <div style="font-size:12px;opacity:.6;margin-top:8px">
      * เลขใบแจ้งหนี้เรียงตามลำดับ ลองเปลี่ยนดูสิ 🤔
    </div>
  </div>

  {% if invoice %}
    <div class="invoice">
      <div class="num">ใบแจ้งหนี้ #{{ view_id }}</div>
      <div class="row"><span class="label">เจ้าของ:</span> {{ invoice.owner }}</div>
      <div class="row"><span class="label">รายการ:</span> {{ invoice.item }}</div>
      <div class="row"><span class="label">ยอดเงิน:</span> {{ invoice.amount }} บาท</div>
      {% if invoice.secret_note %}
        <div class="secret">{{ invoice.secret_note }}</div>
      {% endif %}
    </div>
  {% else %}
    <div class="invoice notfound">ไม่พบใบแจ้งหนี้เลข #{{ view_id }}</div>
  {% endif %}
</body>
</html>
"""


def render(view_id):
    invoice = INVOICES.get(view_id)  # *** ช่องโหว่: ไม่เช็คว่าเป็นของ current user ***
    return render_template_string(
        PAGE,
        me_name=CURRENT_USER_NAME,
        me_id=CURRENT_USER_ID,
        view_id=view_id,
        invoice=invoice,
    )


@app.route("/")
def index():
    # หน้าแรก: เปิดใบแจ้งหนี้ของ user ที่ login อยู่
    return render(CURRENT_USER_ID)


@app.route("/invoice/<int:invoice_id>")
def invoice(invoice_id):
    # ดูใบแจ้งหนี้ตามเลข id ที่ส่งมา — ไม่ตรวจสิทธิ์ (IDOR)
    return render(invoice_id)


@app.route("/go")
def go():
    # ช่องกรอกเลขในหน้าเว็บ (ใช้ดูใน iframe ได้ ไม่ต้องแก้ URL เอง)
    try:
        view_id = int(request.args.get("id", CURRENT_USER_ID))
    except ValueError:
        view_id = CURRENT_USER_ID
    return render(view_id)


@app.route("/healthz")
def healthz():
    """ใช้สำหรับ Lab Manager เช็คว่า container พร้อมหรือยัง"""
    return {"status": "ok"}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
