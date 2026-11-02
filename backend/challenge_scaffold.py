#!/usr/bin/env python3
"""
challenge_scaffold.py — logic กลางสำหรับ "ต่อสาย/ถอดสาย" ด่านเข้า-ออกระบบ

เดิม logic นี้อยู่ใน new_challenge.py (CLI) อย่างเดียว ตอนนี้ย้ายมาไว้ตรงกลาง
เพื่อให้ "หน้า admin อัปโหลดสคริปต์" เรียกใช้ logic ตัวเดียวกันได้ (ไม่เขียนซ้ำ)

ต่อสาย 1 ด่าน = เขียนไฟล์ + แก้ 4 จุด (เหมือน new_challenge.py เดิม):
    1. challenges/<id>/app.py + requirements.txt
    2. Dockerfile             (marker NEW_CHALLENGE_INSTALL)
    3. supervisord.conf       (marker NEW_CHALLENGE_PROGRAM)
    4. lab-manager/docker_client.py (markers NEW_CHALLENGE_PROFILE + NEW_CHALLENGE_WEB_PORT)
    5. platform-backend/catalog.py  (BUILTIN_PLAYABLE)

ถอดสาย = ย้อนทั้งหมด (ไว้ rollback ตอน build ล้ม) — ไม่แตะ DB และไม่แตะ seed_data
"""

import re
import shutil
from pathlib import Path

# โฟลเดอร์ backend = ที่ไฟล์นี้อยู่
BACKEND = Path(__file__).resolve().parent
CHALLENGES_DIR = BACKEND / "challenges"
DOCKERFILE = BACKEND / "Dockerfile"
SUPERVISORD = BACKEND / "supervisord.conf"
DOCKER_CLIENT = BACKEND / "lab-manager" / "docker_client.py"
CATALOG = BACKEND / "platform-backend" / "catalog.py"

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")

# จำกัดขนาดสคริปต์ที่อัปโหลด (กันไฟล์ใหญ่เกิน) — 256 KB
MAX_UPLOAD_BYTES = 256 * 1024


class ScaffoldError(Exception):
    """error ระหว่างต่อสาย/ถอดสายด่าน (เอาไปแปลงเป็นข้อความให้ frontend)"""


# --------------------------------------------------------------------------
# เทมเพลตเริ่มต้น (ใช้เมื่อไม่ได้อัปโหลด app.py มา)
# --------------------------------------------------------------------------
APP_TEMPLATE = '''\
"""
Challenge: {title} ({category})
สร้างจากเทมเพลตเริ่มต้น — แก้ส่วน "ใส่ช่องโหว่ตรงนี้" ให้เป็นโจทย์จริง
"""
import os
from flask import Flask, request, render_template_string

app = Flask(__name__)
FLAG = os.environ.get("CHALLENGE_FLAG", "FLAG{{replace_me_{id_underscore}}}")

PAGE = """
<!doctype html><html><head><meta charset="utf-8"><title>{title}</title></head>
<body style="font-family:system-ui;background:#1C1A16;color:#F2F4F1;max-width:640px;margin:0 auto;padding:24px">
  <h1 style="color:#FFB020">{title}</h1>
  <p>Skeleton ready — edit challenges/{id}/app.py</p>
  <form method="GET" action="/go"><input name="q"><button>Send</button></form>
  {{% if echo is not none %}}<p>You typed: {{{{ echo }}}}</p>{{% endif %}}
</body></html>
"""

@app.route("/")
def index():
    return render_template_string(PAGE, echo=None)

@app.route("/go")
def go():
    return render_template_string(PAGE, echo=request.args.get("q", ""))

@app.route("/healthz")
def healthz():
    return {{"status": "ok"}}, 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port={port})
'''

REQUIREMENTS_DEFAULT = "Flask==3.0.3\n"

DOCKERFILE_BLOCK = """\
# --- Challenge: {id} (web, port {port}) ---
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
# helpers
# --------------------------------------------------------------------------
def existing_web_ports() -> set:
    """อ่าน port ที่ใช้อยู่จาก docker_client.py (ไม่ต้อง import docker)"""
    text = DOCKER_CLIENT.read_text(encoding="utf-8")
    m = re.search(r"CHALLENGE_WEB_PORT\s*=\s*\{(.*?)\}", text, re.S)
    if not m:
        return set()
    return {int(p) for p in re.findall(r":\s*(\d+)", m.group(1))}


def pick_free_port() -> int:
    used = existing_web_ports()
    return (max(used) + 1) if used else 5000


def insert_before_marker(path: Path, marker: str, block: str, dup_check: str) -> bool:
    """แทรก block เหนือบรรทัดที่มี marker; ข้ามถ้ามี dup_check อยู่แล้ว"""
    text = path.read_text(encoding="utf-8")
    if dup_check in text:
        return False
    if marker not in text:
        raise ScaffoldError(f"ไม่พบ marker '{marker}' ใน {path.name} (ไฟล์อาจถูกแก้)")
    out = []
    for line in text.splitlines(keepends=True):
        if marker in line:
            out.append(block)
        out.append(line)
    path.write_text("".join(out), encoding="utf-8")
    return True


def _add_to_builtin_playable(cid: str):
    text = CATALOG.read_text(encoding="utf-8")
    m = re.search(r"BUILTIN_PLAYABLE\s*=\s*\{([^}]*)\}", text)
    if not m:
        return
    members = re.findall(r'"([^"]+)"', m.group(1))
    if cid in members:
        return
    members.append(cid)
    new_set = "BUILTIN_PLAYABLE = {" + ", ".join(f'"{x}"' for x in members) + "}"
    CATALOG.write_text(text[:m.start()] + new_set + text[m.end():], encoding="utf-8")


def _remove_from_builtin_playable(cid: str):
    text = CATALOG.read_text(encoding="utf-8")
    m = re.search(r"BUILTIN_PLAYABLE\s*=\s*\{([^}]*)\}", text)
    if not m:
        return
    members = [x for x in re.findall(r'"([^"]+)"', m.group(1)) if x != cid]
    new_set = "BUILTIN_PLAYABLE = {" + ", ".join(f'"{x}"' for x in members) + "}"
    CATALOG.write_text(text[:m.start()] + new_set + text[m.end():], encoding="utf-8")


# --------------------------------------------------------------------------
# ต่อสาย (scaffold)
# --------------------------------------------------------------------------
def scaffold_challenge(
    cid: str,
    *,
    port: int = 0,
    title: str = "",
    category: str = "",
    app_code: str | None = None,
    requirements: str | None = None,
) -> dict:
    """
    ต่อสายด่านใหม่เข้าระบบ (ไม่แตะ DB — ให้ caller จัดการ DB เอง)
    - app_code ว่าง = ใช้เทมเพลต, มีค่า = ใช้ไฟล์ที่อัปโหลดมา
    คืน {"port": <port ที่ใช้>}
    """
    cid = (cid or "").strip().lower()
    if not ID_RE.match(cid):
        raise ScaffoldError("id ใช้ได้เฉพาะ a-z 0-9 และ - (เช่น csrf-demo)")

    for p in (DOCKERFILE, SUPERVISORD, DOCKER_CLIENT, CATALOG):
        if not p.exists():
            raise ScaffoldError(f"ไม่พบไฟล์ {p.name} — โครงโปรเจคไม่ครบ")

    if app_code is not None and len(app_code.encode("utf-8")) > MAX_UPLOAD_BYTES:
        raise ScaffoldError("ไฟล์ app.py ใหญ่เกิน 256 KB")

    used = existing_web_ports()
    port = port or pick_free_port()
    if port in used:
        raise ScaffoldError(f"port {port} ถูกใช้โดยด่านอื่นแล้ว — เลือกเลขอื่น")

    cdir = CHALLENGES_DIR / cid
    if cdir.exists():
        raise ScaffoldError(f"โฟลเดอร์ challenges/{cid}/ มีอยู่แล้ว — ลบก่อนหรือใช้ id อื่น")

    title = title or cid
    category = category or "Uncategorized"

    # ----- 1) เขียนไฟล์ด่าน -----
    cdir.mkdir(parents=True)
    if app_code is not None:
        (cdir / "app.py").write_text(app_code, encoding="utf-8")
    else:
        (cdir / "app.py").write_text(
            APP_TEMPLATE.format(
                title=title, category=category, id=cid,
                id_underscore=cid.replace("-", "_"), port=port,
            ),
            encoding="utf-8",
        )
    (cdir / "requirements.txt").write_text(
        requirements if requirements else REQUIREMENTS_DEFAULT, encoding="utf-8"
    )

    # ----- 2-5) ต่อสาย -----
    insert_before_marker(
        DOCKERFILE, "NEW_CHALLENGE_INSTALL",
        DOCKERFILE_BLOCK.format(id=cid, port=port),
        dup_check=f"/app/challenges/{cid} ",
    )
    insert_before_marker(
        SUPERVISORD, "NEW_CHALLENGE_PROGRAM",
        SUPERVISORD_BLOCK.format(id=cid, port=port),
        dup_check=f"[program:{cid}]",
    )
    insert_before_marker(
        DOCKER_CLIENT, "NEW_CHALLENGE_PROFILE",
        f'    "{cid}":   {{"allow_privesc": False, "needs_internet": False}},\n',
        dup_check=f'"{cid}":',
    )
    insert_before_marker(
        DOCKER_CLIENT, "NEW_CHALLENGE_WEB_PORT",
        f'    "{cid}": {port},\n',
        dup_check=f'"{cid}": {port},',
    )
    _add_to_builtin_playable(cid)

    return {"port": port}


# --------------------------------------------------------------------------
# ถอดสาย (unscaffold) — ไว้ rollback ตอน build ล้ม
# --------------------------------------------------------------------------
def _strip_lines(path: Path, keep) -> int:
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    out = [ln for ln in lines if keep(ln)]
    removed = len(lines) - len(out)
    if removed:
        path.write_text("".join(out), encoding="utf-8")
    return removed


def unscaffold_challenge(cid: str):
    """ถอดสายด่านออกจากทุกจุด (ย้อน scaffold) — ไม่แตะ DB/seed_data; รันซ้ำได้"""
    cid = (cid or "").strip().lower()
    if not ID_RE.match(cid):
        raise ScaffoldError("id ไม่ถูกต้อง")

    # 1) ลบโฟลเดอร์
    d = CHALLENGES_DIR / cid
    if d.exists():
        shutil.rmtree(d)

    # 2) docker_client.py — ลบบรรทัด key ของทั้ง PROFILES และ WEB_PORT
    pat = re.compile(r'^\s*"' + re.escape(cid) + r'"\s*:')
    _strip_lines(DOCKER_CLIENT, lambda ln: not pat.match(ln))

    # 3) supervisord.conf — ลบบล็อก [program:<id>]
    lines = SUPERVISORD.read_text(encoding="utf-8").splitlines(keepends=True)
    prog = f"[program:{cid}]"
    try:
        i = next(idx for idx, ln in enumerate(lines) if ln.strip() == prog)
        start = i - 1 if i > 0 and lines[i - 1].lstrip().startswith(";") else i
        end = i
        while end < len(lines) and not lines[end].startswith("stderr_logfile"):
            end += 1
        end += 1
        if end < len(lines) and lines[end].strip() == "":
            end += 1
        del lines[start:end]
        SUPERVISORD.write_text("".join(lines), encoding="utf-8")
    except StopIteration:
        pass

    # 4) Dockerfile — ลบบรรทัดที่อ้างถึงด่านนี้
    ref = re.compile(r"challenges/" + re.escape(cid) + r"(?![\w-])")
    head = re.compile(r"Challenge:\s*" + re.escape(cid) + r"(?![\w-])")
    _strip_lines(DOCKERFILE, lambda ln: not (ref.search(ln) or head.search(ln)))

    # 5) catalog.py — เอา id ออกจาก BUILTIN_PLAYABLE
    _remove_from_builtin_playable(cid)
