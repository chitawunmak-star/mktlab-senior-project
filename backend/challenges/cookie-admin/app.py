"""
Challenge: แอบเป็นแอดมินด้วยคุกกี้ (Broken Access Control)
ช่องโหว่: เว็บเช็คสิทธิ์จากคุกกี้ 'role' ที่ client แก้ได้เอง
          -> เปลี่ยน role=guest เป็น role=admin แล้วเข้า /panel เห็น flag
"""

import os
from flask import Flask, request, make_response, render_template_string

app = Flask(__name__)
FLAG = os.environ.get("CHALLENGE_FLAG", "FLAG{c00k13_r0l3_15_n0t_s3cur3}")

PAGE = """
<!doctype html><html lang="th"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Members Area</title>
<style>
 body{font-family:system-ui,sans-serif;background:#1C1A16;color:#F2F4F1;
      max-width:620px;margin:0 auto;padding:24px}
 h1{color:#FFB020}
 .box{background:#31302E;border-radius:12px;padding:18px;margin-top:16px}
 a{color:#0B7A72;font-weight:bold}
 .flag{background:#2a1414;border:1px solid #842E2E;border-radius:8px;
       padding:12px;margin-top:12px;color:#ffb3b3;font-weight:bold}
 code{background:#1C1A16;padding:2px 6px;border-radius:4px}
</style></head><body>
<h1>🔐 Members Area</h1>
<div class="box">
  <p>สถานะของคุณตอนนี้: <b>{{ role }}</b></p>
  <p>อยากเข้าหน้าผู้ดูแลระบบ? ไปที่ <a href="/panel">/panel</a></p>
  <p style="font-size:12px;opacity:.6">
    * เว็บจำสิทธิ์คุณไว้ในคุกกี้ชื่อ <code>role</code> 🍪</p>
</div>
</body></html>
"""

PANEL = """
<!doctype html><html lang="th"><head><meta charset="utf-8">
<title>Admin Panel</title>
<style>
 body{font-family:system-ui,sans-serif;background:#1C1A16;color:#F2F4F1;
      max-width:620px;margin:0 auto;padding:24px}
 h1{color:#FFB020}
 .box{background:#31302E;border-radius:12px;padding:18px;margin-top:16px}
 .flag{background:#13261a;border:1px solid #0B7A72;border-radius:8px;
       padding:12px;margin-top:12px;color:#86efac;font-weight:bold}
 .deny{color:#ff9b9b;font-weight:bold}
</style></head><body>
<h1>🛠️ Admin Panel</h1>
<div class="box">
{% if is_admin %}
  <p>ยินดีต้อนรับ ผู้ดูแลระบบ 👑</p>
  <div class="flag">{{ flag }}</div>
{% else %}
  <p class="deny">⛔ เฉพาะผู้ดูแลระบบเท่านั้น (role ของคุณไม่ใช่ admin)</p>
{% endif %}
</div>
</body></html>
"""


@app.route("/")
def index():
    role = request.cookies.get("role", "guest")
    resp = make_response(render_template_string(PAGE, role=role))
    # ตั้งคุกกี้ให้ผู้เล่นเป็น guest (แต่ client แก้เองได้ = ช่องโหว่)
    if "role" not in request.cookies:
        resp.set_cookie("role", "guest")
    return resp


@app.route("/panel")
def panel():
    # *** ช่องโหว่: เชื่อค่า role จากคุกกี้ที่ client ควบคุมได้ ***
    role = request.cookies.get("role", "guest")
    return render_template_string(PANEL, is_admin=(role == "admin"), flag=FLAG)


@app.route("/healthz")
def healthz():
    return {"status": "ok"}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003)