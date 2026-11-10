"""
Challenge: แก้โปรไฟล์แล้วกลายเป็นแอดมิน — Mass Assignment (Broken Access Control)
ช่องโหว่: API แก้โปรไฟล์เอา "ทุกช่อง" ที่ client ส่งมาอัปเดตลงข้อมูลผู้ใช้ตรงๆ
          ฟอร์มบนหน้าเว็บส่งแค่ display_name กับ bio แต่ถ้าผู้เล่นแอบส่ง "role": "admin" ไปด้วย
          เซิร์ฟเวอร์ก็รับไว้ -> เข้าหน้า /admin แล้วเห็น flag
"""

import os
from flask import Flask, jsonify, request, render_template_string

app = Flask(__name__)
FLAG = os.environ.get("CHALLENGE_FLAG", "FLAG{m4ss_4ss1gnm3nt_r0l3_3sc4l4t10n}")

# ผู้ใช้คนเดียวต่อ lab (แต่ละผู้เล่นได้ container ของตัวเอง)
USER = {"username": "player01", "display_name": "Player 01", "bio": "", "role": "member"}
EDITABLE_ON_FORM = ("display_name", "bio")  # ช่องที่ "ตั้งใจ" ให้แก้

PAGE = """
<!doctype html><html lang="th"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MyProfile</title>
<style>
 body{font-family:system-ui,sans-serif;background:#1C1A16;color:#F2F4F1;max-width:640px;margin:0 auto;padding:24px}
 h1{color:#FFB020}
 .box{background:#31302E;border-radius:12px;padding:18px;margin-top:16px}
 label{display:block;font-weight:bold;margin:12px 0 6px}
 input,textarea{width:100%;box-sizing:border-box;padding:10px;border-radius:8px;border:0;font-size:15px}
 button{margin-top:14px;background:#0B7A72;color:#fff;border:0;border-radius:8px;padding:10px 18px;font-weight:bold;cursor:pointer}
 a{color:#FFB020;font-weight:bold}
 .badge{display:inline-block;background:#1C1A16;color:#FFB020;border-radius:6px;padding:2px 8px;font-size:13px}
 #msg{margin-top:10px;font-weight:bold;color:#86efac}
</style></head><body>
<h1>👤 โปรไฟล์ของฉัน</h1>
<div class="box">
  <p>ผู้ใช้: <b id="u"></b> · สิทธิ์: <span class="badge" id="r"></span></p>
  <p>หน้าผู้ดูแลระบบ: <a href="/admin">/admin</a> (เฉพาะ role = admin)</p>
</div>
<div class="box">
  <form id="f">
    <label>ชื่อที่แสดง</label><input id="display_name">
    <label>แนะนำตัว</label><textarea id="bio" rows="3"></textarea>
    <button>บันทึกโปรไฟล์</button>
    <div id="msg"></div>
  </form>
</div>
<script>
async function load() {
  const me = await (await fetch('/api/profile')).json();
  document.getElementById('u').textContent = me.username;
  document.getElementById('r').textContent = me.role;
  document.getElementById('display_name').value = me.display_name;
  document.getElementById('bio').value = me.bio;
}
document.getElementById('f').addEventListener('submit', async (e) => {
  e.preventDefault();
  // ฟอร์มส่งแค่ 2 ช่องนี้ ... แต่ API รับอะไรบ้างล่ะ?
  const body = {
    display_name: document.getElementById('display_name').value,
    bio: document.getElementById('bio').value,
  };
  const res = await fetch('/api/profile', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body),
  });
  document.getElementById('msg').textContent = (await res.json()).message;
  load();
});
load();
</script>
</body></html>
"""

ADMIN = """
<!doctype html><html lang="th"><head><meta charset="utf-8"><title>Admin</title>
<style>body{font-family:system-ui,sans-serif;background:#1C1A16;color:#F2F4F1;max-width:640px;margin:0 auto;padding:24px}
h1{color:#FFB020}.box{background:#31302E;border-radius:12px;padding:18px}
.flag{background:#13261a;border:1px solid #0B7A72;border-radius:8px;padding:12px;margin-top:12px;color:#86efac;font-weight:bold}
.deny{color:#ff9b9b;font-weight:bold}a{color:#FFB020}</style></head><body>
<h1>🛠️ Admin Panel</h1><div class="box">
{% if ok %}<p>ยินดีต้อนรับ ผู้ดูแลระบบ 👑</p><div class="flag">{{ flag }}</div>
{% else %}<p class="deny">⛔ เฉพาะผู้ใช้ที่มี role = admin (ตอนนี้คุณเป็น {{ role }})</p><p><a href="/">กลับหน้าโปรไฟล์</a></p>{% endif %}
</div></body></html>
"""


@app.route("/")
def index():
    return PAGE


@app.route("/api/profile", methods=["GET"])
def get_profile():
    return jsonify(USER)


@app.route("/api/profile", methods=["POST"])
def update_profile():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"message": "ต้องส่งข้อมูลเป็น JSON"}), 400
    # *** ช่องโหว่ (Mass Assignment): อัปเดตทุก key ที่ส่งมา ไม่กรองเฉพาะ EDITABLE_ON_FORM ***
    #     ที่ถูกควรเป็น: for k in EDITABLE_ON_FORM: if k in data: USER[k] = str(data[k])
    for key, value in data.items():
        if key == "username":
            continue  # กันผู้เล่นเปลี่ยนชื่อผู้ใช้จนงง (ไม่เกี่ยวกับโจทย์)
        USER[key] = str(value)[:200]
    return jsonify({"message": "บันทึกโปรไฟล์แล้ว ✓"})


@app.route("/admin")
def admin():
    return render_template_string(ADMIN, ok=USER.get("role") == "admin", role=USER.get("role"), flag=FLAG)


@app.route("/healthz")
def healthz():
    return {"status": "ok"}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5006)
