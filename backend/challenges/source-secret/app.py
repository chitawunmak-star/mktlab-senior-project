"""
Challenge: ความลับในซอร์สโค้ด (Information Disclosure)
ช่องโหว่: ทิ้งข้อมูลสำคัญไว้ในซอร์สโค้ด/ไฟล์ที่เข้าถึงได้ (comment, robots.txt, ไฟล์สำรอง)
"""

import os
from flask import Flask, Response

app = Flask(__name__)
FLAG = os.environ.get("CHALLENGE_FLAG", "FLAG{d0nt_l34v3_s3cr3ts_1n_s0urc3}")

HOME = """
<!doctype html><html lang="th"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MKT Corp — Coming Soon</title>
<style>
 body{font-family:system-ui,sans-serif;background:#1C1A16;color:#F2F4F1;
      max-width:620px;margin:0 auto;padding:40px 24px;text-align:center}
 h1{color:#FFB020}
 .box{background:#31302E;border-radius:12px;padding:24px;margin-top:20px}
</style></head><body>
<h1>MKT Corp</h1>
<div class="box">
  <h2>เว็บไซต์กำลังปรับปรุง 🚧</h2>
  <p>เรากำลังพัฒนาระบบใหม่ กลับมาเยี่ยมใหม่เร็วๆ นี้</p>
  <p style="opacity:.6;font-size:13px">ทีมงานยังจัดระเบียบไฟล์ไม่เสร็จ...</p>
</div>
<!-- หมายเหตุทีมงาน: ไฟล์สำรองอยู่ที่ /backup.txt อย่าลืมลบก่อนเปิดเว็บจริง! -->
<!-- (เช็ค /robots.txt ด้วยว่ามีอะไรที่ไม่อยากให้ค้นเจอ) -->
</body></html>
"""


@app.route("/")
def index():
    return HOME


@app.route("/robots.txt")
def robots():
    # robots.txt บอก "อย่าค้น" แต่กลับเผยที่อยู่ของไฟล์ลับให้คนเห็น
    return Response("User-agent: *\nDisallow: /backup.txt\n", mimetype="text/plain")


@app.route("/backup.txt")
def backup():
    # ไฟล์สำรองที่ลืมลบ — มี flag อยู่ข้างใน
    body = (
        "# backup config (internal only)\n"
        "site = MKT Corp\n"
        "admin_note = ย้ายเซิร์ฟเวอร์เสร็จแล้ว\n"
        f"recovery_key = {FLAG}\n"
    )
    return Response(body, mimetype="text/plain")


@app.route("/healthz")
def healthz():
    return {"status": "ok"}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5004)