#!/usr/bin/env python3
"""
new_challenge.py — สร้างโครงด่าน "เว็บ" ใหม่อัตโนมัติ (scaffold)

สคริปต์นี้ช่วยลดงานซ้ำซากตอนเพิ่มด่านใหม่: แทนที่จะไปแก้ไฟล์ 5 ที่ด้วยมือ
สคริปต์จะสร้างโฟลเดอร์ challenges/<id>/ (app.py + requirements.txt) ให้
แล้ว "ต่อสาย" อัตโนมัติใน 4 ไฟล์:
    1. Dockerfile              — บล็อกติดตั้งด่าน
    2. supervisord.conf        — [program:<id>] ให้ด่านรันตอน container start
    3. lab-manager/docker_client.py — CHALLENGE_PROFILES + CHALLENGE_WEB_PORT
    4. platform-backend/catalog.py  — ใส่ id ลง BUILTIN_PLAYABLE (ให้หน้า admin
                                       รู้ว่าด่านนี้มีโค้ด lab แล้ว)

รองรับเฉพาะด่านแบบ "เว็บ" (Flask รันบน port) ซึ่งเป็นแบบที่พบบ่อยสุด
ด่านแบบ OS/privesc (SSH + SUID) ซับซ้อนกว่า ต้องทำมือ

วิธีใช้ (รันจากโฟลเดอร์ backend):
    python new_challenge.py --id csrf-transfer --title "โอนเงินข้ามเว็บ" --category CSRF
    # จะเลือก port ว่างให้อัตโนมัติ (ไล่ต่อจากด่านเว็บล่าสุด)

    # หรือระบุเองครบ:
    python new_challenge.py --id csrf-transfer --port 5003 \
        --title "โอนเงินข้ามเว็บ" --category CSRF --difficulty 2 \
        --description "ปลอมคำขอโอนเงินจากเว็บอื่น"

ปลอดภัย: ถ้าโฟลเดอร์ด่านมีอยู่แล้ว หรือ id ถูกต่อสายไปแล้ว สคริปต์จะไม่เขียนทับ
"""

import argparse
import re
import sys
from pathlib import Path

# โฟลเดอร์ backend = ที่อยู่ของสคริปต์นี้
BACKEND = Path(__file__).resolve().parent
CHALLENGES_DIR = BACKEND / "challenges"
DOCKERFILE = BACKEND / "Dockerfile"
SUPERVISORD = BACKEND / "supervisord.conf"
DOCKER_CLIENT = BACKEND / "lab-manager" / "docker_client.py"
CATALOG = BACKEND / "platform-backend" / "catalog.py"

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")


# --------------------------------------------------------------------------
# เทมเพลตไฟล์ของด่านใหม่
# --------------------------------------------------------------------------

APP_TEMPLATE = '''\
"""
Challenge: {title} ({category})
ช่องโหว่: <เขียนสั้นๆ ว่าด่านนี้ให้เจาะช่องโหว่อะไร>

หมายเหตุ: ไฟล์นี้ถูกสร้างโดย new_challenge.py เป็นโครงเริ่มต้น
          แก้ตรงส่วน "เขียนช่องโหว่ของคุณตรงนี้" ให้เป็นด่านจริง
"""

import os
from flask import Flask, request, render_template_string

app = Flask(__name__)

# FLAG สุ่มต่อ instance ผ่าน env var (Lab Manager ใส่ให้ตอนสร้าง container)
FLAG = os.environ.get("CHALLENGE_FLAG", "FLAG{{replace_me_{id_underscore}}}")

PAGE = """
<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background:#1C1A16; color:#F2F4F1;
           max-width:640px; margin:0 auto; padding:24px; }}
    h1 {{ color:#FFB020; }}
    .box {{ background:#31302E; border-radius:12px; padding:18px; margin-top:16px; }}
    input {{ background:#BEBEBE; color:#1C1A16; border:none; border-radius:6px;
            padding:8px; font-weight:bold; }}
    button {{ background:#0B7A72; color:#F2F4F1; border:none; border-radius:6px;
             padding:9px 16px; font-weight:bold; cursor:pointer; }}
  </style>
</head>
<body>
  <h1>{title}</h1>
  <div class="box">
    <!-- ======== เขียนช่องโหว่ของคุณตรงนี้ ======== -->
    <p>โครงด่านพร้อมแล้ว — แก้ไฟล์ challenges/{id}/app.py เพื่อใส่ช่องโหว่จริง</p>
    <form method="GET" action="/go">
      <input name="q" placeholder="ลองพิมพ์อะไรสักอย่าง">
      <button type="submit">ส่ง</button>
    </form>
    {{% if echo is not none %}}
      <p style="margin-top:12px">คุณพิมพ์: {{{{ echo }}}}</p>
    {{% endif %}}
  </div>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(PAGE, echo=None)


@app.route("/go")
def go():
    # ตัวอย่าง: สะท้อนค่ากลับ (ยังไม่ใช่ช่องโหว่จริง — แก้ให้เป็นด่านของคุณ)
    q = request.args.get("q", "")
    return render_template_string(PAGE, echo=q)


@app.route("/healthz")
def healthz():
    """Lab Manager ใช้เช็คว่า container พร้อมหรือยัง"""
    return {{"status": "ok"}}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port={port})
'''

REQUIREMENTS_TEMPLATE = "Flask==3.0.3\n"

DOCKERFILE_BLOCK = """\
# --- ติดตั้งไฟล์ของ Challenge: {id} (web, port {port}) ---
COPY challenges/{id}/requirements.txt /app/challenges/{id}/requirements.txt
RUN pip install --no-cache-dir -r /app/challenges/{id}/requirements.txt
COPY challenges/{id} /app/challenges/{id}
RUN chown -R labuser:labuser /app/challenges/{id}

"""

SUPERVISORD_BLOCK = """\
; --- Challenge: {id} (web, port {port}) ---
[program:{id}]
command=python3 /app/challenges/{id}/app.py
directory=/app/challenges/{id}
user=labuser
autostart=true
autorestart=true
stdout_logfile=/var/log/supervisor/{id}.out.log
stderr_logfile=/var/log/supervisor/{id}.err.log

"""


# --------------------------------------------------------------------------
# ตัวช่วย
# --------------------------------------------------------------------------

def fail(msg: str):
    print(f"❌ {msg}")
    sys.exit(1)


def existing_web_ports() -> set:
    """อ่าน port ของด่านเว็บที่มีอยู่จาก docker_client.py (ไม่ต้อง import docker)"""
    text = DOCKER_CLIENT.read_text(encoding="utf-8")
    m = re.search(r"CHALLENGE_WEB_PORT\s*=\s*\{(.*?)\}", text, re.S)
    if not m:
        return set()
    return {int(p) for p in re.findall(r":\s*(\d+)", m.group(1))}


def insert_before_marker(path: Path, marker: str, block: str, dup_check: str) -> bool:
    """แทรก block เหนือบรรทัดที่มี marker; คืน False ถ้า dup_check มีอยู่แล้ว"""
    text = path.read_text(encoding="utf-8")
    if dup_check in text:
        print(f"  (ข้าม {path.name}: ต่อสายไว้แล้ว)")
        return False
    if marker not in text:
        fail(f"ไม่พบ marker ใน {path.name} — ไฟล์อาจถูกแก้ ลองดู marker '{marker}'")
    lines = text.splitlines(keepends=True)
    out = []
    for line in lines:
        if marker in line:
            out.append(block)
        out.append(line)
    path.write_text("".join(out), encoding="utf-8")
    print(f"  ✓ อัปเดต {path.name}")
    return True


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="สร้างโครงด่านเว็บใหม่ + ต่อสายอัตโนมัติ")
    ap.add_argument("--id", required=True, help="id ของด่าน (a-z 0-9 และ - เช่น csrf-transfer)")
    ap.add_argument("--port", type=int, default=0, help="web port ภายใน container (เว้นว่าง = เลือกให้อัตโนมัติ)")
    ap.add_argument("--title", default="", help="ชื่อด่าน")
    ap.add_argument("--category", default="", help="หมวด เช่น CSRF")
    ap.add_argument("--difficulty", type=int, default=1, help="1=ง่าย 2=กลาง 3=ยาก")
    ap.add_argument("--description", default="", help="คำอธิบายสั้นๆ")
    args = ap.parse_args()

    cid = args.id.strip().lower()
    if not ID_RE.match(cid):
        fail("id ใช้ได้เฉพาะ a-z 0-9 และ - (ขึ้นต้นด้วยตัวอักษร/ตัวเลข เช่น csrf-transfer)")

    # ----- ตรวจไฟล์หลักครบไหม -----
    for p in (DOCKERFILE, SUPERVISORD, DOCKER_CLIENT, CATALOG):
        if not p.exists():
            fail(f"ไม่พบไฟล์ {p} — ต้องรันสคริปต์นี้จากโฟลเดอร์ backend")

    # ----- เลือก port -----
    used = existing_web_ports()
    port = args.port or (max(used) + 1 if used else 5000)
    if port in used:
        fail(f"port {port} ถูกใช้โดยด่านอื่นแล้ว — เลือก port อื่น หรือเว้น --port ให้เลือกเอง")

    title = args.title or cid
    category = args.category or "Uncategorized"

    print(f"\n🚀 สร้างด่านใหม่: {cid} (web, port {port})\n")

    # ----- 1) สร้างโฟลเดอร์ด่าน -----
    cdir = CHALLENGES_DIR / cid
    if cdir.exists():
        fail(f"โฟลเดอร์ {cdir} มีอยู่แล้ว — ลบก่อน หรือใช้ id อื่น")
    cdir.mkdir(parents=True)
    (cdir / "app.py").write_text(
        APP_TEMPLATE.format(
            title=title, category=category, id=cid,
            id_underscore=cid.replace("-", "_"), port=port,
        ),
        encoding="utf-8",
    )
    (cdir / "requirements.txt").write_text(REQUIREMENTS_TEMPLATE, encoding="utf-8")
    print(f"  ✓ สร้าง challenges/{cid}/ (app.py + requirements.txt)")

    # ----- 2) ต่อสาย Dockerfile -----
    insert_before_marker(
        DOCKERFILE, "NEW_CHALLENGE_INSTALL",
        DOCKERFILE_BLOCK.format(id=cid, port=port),
        dup_check=f"/app/challenges/{cid} ",
    )

    # ----- 3) ต่อสาย supervisord.conf -----
    insert_before_marker(
        SUPERVISORD, "NEW_CHALLENGE_PROGRAM",
        SUPERVISORD_BLOCK.format(id=cid, port=port),
        dup_check=f"[program:{cid}]",
    )

    # ----- 4) ต่อสาย docker_client.py (profile + web port) -----
    profile_line = f'    "{cid}":   {{"allow_privesc": False, "needs_internet": False}},\n'
    insert_before_marker(
        DOCKER_CLIENT, "NEW_CHALLENGE_PROFILE", profile_line,
        dup_check=f'"{cid}":',
    )
    webport_line = f'    "{cid}": {port},\n'
    insert_before_marker(
        DOCKER_CLIENT, "NEW_CHALLENGE_WEB_PORT", webport_line,
        dup_check=f'"{cid}": {port},',
    )

    # ----- 5) ใส่ id ลง BUILTIN_PLAYABLE ใน catalog.py -----
    _add_to_builtin_playable(cid)

    # ----- สรุป + ขั้นตอนต่อไป -----
    print(f"""
✅ เสร็จแล้ว! ด่าน "{cid}" ถูกต่อสายเข้าระบบเรียบร้อย

ขั้นตอนต่อไป:
  1. แก้ช่องโหว่จริงใน  challenges/{cid}/app.py
  2. rebuild image:     docker build -t cyber-range-lab:dev .
  3. restart Lab Manager (Ctrl+C แล้ว python api.py) และ Platform (python app.py)
  4. เข้าหน้า Admin -> คลังด่าน -> เพิ่มด่าน id "{cid}" แล้วติ๊ก "เปิดให้เล่น"
     (หรือใช้ค่าที่กรอกมา: title="{title}", category="{category}",
      difficulty={args.difficulty})
""")


def _add_to_builtin_playable(cid: str):
    """เพิ่ม id ลง set BUILTIN_PLAYABLE ใน catalog.py (ให้หน้า admin รู้ว่ามีโค้ดแล้ว)"""
    text = CATALOG.read_text(encoding="utf-8")
    m = re.search(r"BUILTIN_PLAYABLE\s*=\s*\{([^}]*)\}", text)
    if not m:
        print("  (ข้าม catalog.py: ไม่พบ BUILTIN_PLAYABLE)")
        return
    members = re.findall(r'"([^"]+)"', m.group(1))
    if cid in members:
        print("  (ข้าม catalog.py: มี id นี้แล้ว)")
        return
    members.append(cid)
    new_set = "BUILTIN_PLAYABLE = {" + ", ".join(f'"{x}"' for x in members) + "}"
    text = text[:m.start()] + new_set + text[m.end():]
    CATALOG.write_text(text, encoding="utf-8")
    print("  ✓ อัปเดต catalog.py (BUILTIN_PLAYABLE)")


if __name__ == "__main__":
    main()
