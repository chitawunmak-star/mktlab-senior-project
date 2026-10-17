#!/usr/bin/env python3
"""
security_check.py — ตรวจความพร้อมด้านความปลอดภัยก่อน demo / ส่งงานจริง

รันจากโฟลเดอร์ backend:
    python security_check.py

เช็คจุดเสี่ยงที่คุยกันไว้: DEV_MODE, secret ที่ยังเป็นค่า default,
.env หลุดขึ้น git, MySQL เปิด port สาธารณะ ฯลฯ แล้วสรุปเป็น checklist

ไม่พึ่ง library ภายนอก (อ่านไฟล์ + git อย่างเดียว) — รันได้ทุกเครื่อง
exit code = 0 ถ้าไม่มี ❌, = 1 ถ้ามีอย่างน้อยหนึ่ง ❌
"""

import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent

# ค่า default ที่ "ต้องเปลี่ยน" ก่อนใช้งานจริง (ตรงกับ .env.example / โค้ด)
DEFAULTS = {
    "JWT_SECRET": "change_me_to_a_long_random_string_at_least_32_chars",
    "JWT_SECRET_CODE": "dev-jwt-secret-change-me",
    "LAB_API_KEY": "dev-secret-key-change-me",
    "MYSQL_ROOT_PASSWORD": "change_me_root_pw",
    "MYSQL_PASSWORD": "change_me_app_pw",
    "DB_PASSWORD": "change_me_app_pw",
}

results = []  # (level, message)   level: "ok" | "warn" | "fail"


def add(level, message):
    results.append((level, message))


def parse_env(path: Path) -> dict:
    """อ่านไฟล์ .env แบบง่ายๆ (KEY=VALUE ต่อบรรทัด)"""
    out = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip()
    return out


# รวมค่า env ที่มีผลจริง: process env ก่อน แล้วค่อย .env ไฟล์ต่างๆ
_env_files = [
    BACKEND / ".env",
    BACKEND / "lab-manager" / ".env",
    BACKEND / "platform-backend" / ".env",
]
_merged = {}
for f in _env_files:
    _merged.update(parse_env(f))


def val(name, default=""):
    """ค่าที่มีผลจริง: process env ชนะ ถ้าไม่มีค่อยดู .env ไฟล์"""
    if name in os.environ:
        return os.environ[name]
    return _merged.get(name, default)


# ==========================================================================
# การตรวจแต่ละข้อ
# ==========================================================================

def check_dev_mode():
    raw = val("LAB_DEV_MODE", "true").strip().lower()
    dev_on = raw not in ("false", "0", "no", "off")
    if dev_on:
        add("fail", "DEV_MODE เปิดอยู่ — รหัส SSH ฟิกซ์เป็น 'player123' ทุก instance "
                    "(ตั้ง env LAB_DEV_MODE=false ก่อน demo)")
    else:
        add("ok", "DEV_MODE ปิดแล้ว (รหัส SSH สุ่มต่อ instance)")


def check_secret(name, label, min_len=0, code_default=None):
    v = val(name, "")
    bad_defaults = {DEFAULTS.get(name, "__none__")}
    if code_default:
        bad_defaults.add(code_default)
    if not v:
        add("warn", f"{label} ยังไม่ได้ตั้ง (ใช้ค่า default ในโค้ด) — ตั้งก่อนขึ้น server จริง")
    elif v in bad_defaults:
        add("fail", f"{label} ยังเป็นค่าตัวอย่าง — เปลี่ยนเป็นค่าสุ่มของจริง")
    elif min_len and len(v) < min_len:
        add("warn", f"{label} สั้นไป (ควร ≥ {min_len} ตัวอักษร)")
    else:
        add("ok", f"{label} ตั้งค่าแล้ว")


def check_db_passwords():
    for name, label in (("MYSQL_ROOT_PASSWORD", "รหัส root ของ MySQL"),
                        ("MYSQL_PASSWORD", "รหัส user ของแอป")):
        v = val(name, "")
        if v and v != DEFAULTS.get(name):
            add("ok", f"{label} เปลี่ยนจากค่าตัวอย่างแล้ว")
        else:
            add("warn", f"{label} ยังเป็นค่าตัวอย่าง — เปลี่ยนก่อนขึ้น server จริง "
                        "(บนเครื่อง dev ปล่อยได้)")


def check_env_not_in_git():
    try:
        r = subprocess.run(
            ["git", "ls-files", ".env", "lab-manager/.env", "platform-backend/.env",
             "*.env"],
            cwd=BACKEND, capture_output=True, text=True, timeout=10,
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        add("warn", "เช็ค git ไม่ได้ (ไม่มี git?) — ตรวจเองว่า .env ไม่ขึ้น repo")
        return
    tracked = [x for x in r.stdout.splitlines() if x.strip()]
    if tracked:
        add("fail", f".env ถูก track ใน git: {', '.join(tracked)} — เอาออกด่วน "
                    "(git rm --cached <ไฟล์>) เพราะมีความลับ")
    else:
        add("ok", ".env ไม่ได้อยู่ใน git (ปลอดภัย)")


def check_gitignore():
    gi = BACKEND.parent / ".gitignore"
    if gi.exists() and ".env" in gi.read_text(encoding="utf-8", errors="ignore"):
        add("ok", ".gitignore กัน .env ไว้แล้ว")
    else:
        add("warn", ".gitignore ไม่ได้กัน .env — เพิ่มบรรทัด .env กันพลาด")


def check_mysql_exposed():
    compose = BACKEND / "docker-compose.db.yml"
    if compose.exists() and '"3306:3306"' in compose.read_text(encoding="utf-8", errors="ignore"):
        add("warn", "MySQL เปิด port 3306 ออก host — โอเคบนเครื่อง dev "
                    "แต่ถ้าขึ้น server จริงให้ลบบรรทัด ports 3306 ออก")
    else:
        add("ok", "MySQL ไม่ได้เปิด port 3306 สู่ host")


# ==========================================================================
# main
# ==========================================================================

def main():
    check_dev_mode()
    check_secret("JWT_SECRET", "JWT_SECRET", min_len=32,
                 code_default=DEFAULTS["JWT_SECRET_CODE"])
    check_secret("LAB_API_KEY", "LAB_API_KEY")
    check_db_passwords()
    check_env_not_in_git()
    check_gitignore()
    check_mysql_exposed()

    icon = {"ok": "✅", "warn": "⚠️ ", "fail": "❌"}
    print("\n=== ตรวจความพร้อมด้านความปลอดภัย (MKTLAB) ===\n")
    for level, msg in results:
        print(f"  {icon[level]} {msg}")

    n_fail = sum(1 for lv, _ in results if lv == "fail")
    n_warn = sum(1 for lv, _ in results if lv == "warn")
    print(f"\nสรุป: ❌ {n_fail} เรื่องต้องแก้  |  ⚠️  {n_warn} เรื่องควรดู\n")
    if n_fail:
        print("ยังไม่พร้อม demo — แก้ ❌ ให้หมดก่อน")
    else:
        print("ผ่านจุดสำคัญแล้ว (ดู ⚠️ ประกอบก่อนขึ้น server จริง)")
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
