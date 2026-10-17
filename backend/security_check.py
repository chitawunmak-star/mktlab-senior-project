#!/usr/bin/env python3
"""
security_check.py - pre-demo / pre-release security readiness check.

Run from the backend folder:
    python security_check.py

Checks the risky spots: DEV_MODE, secrets still at defaults, .env leaking into
git, exposed MySQL port, etc., then prints a checklist.

No external libraries (reads files + git only) - runs anywhere.
Exit code = 0 if no FAIL, = 1 if at least one FAIL.
"""

import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent

# default values that MUST be changed before real use (match .env.example / code)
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
    """Read a .env file simply (KEY=VALUE per line)."""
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


# merge the effective env: process env wins, then the .env files
_env_files = [
    BACKEND / ".env",
    BACKEND / "lab-manager" / ".env",
    BACKEND / "platform-backend" / ".env",
]
_merged = {}
for f in _env_files:
    _merged.update(parse_env(f))


def val(name, default=""):
    """Effective value: process env wins, else the .env files."""
    if name in os.environ:
        return os.environ[name]
    return _merged.get(name, default)


# ==========================================================================
# Individual checks
# ==========================================================================

def check_dev_mode():
    raw = val("LAB_DEV_MODE", "true").strip().lower()
    dev_on = raw not in ("false", "0", "no", "off")
    if dev_on:
        add("fail", "DEV_MODE is ON - SSH password is fixed to 'player123' for every "
                    "instance (set env LAB_DEV_MODE=false before a demo)")
    else:
        add("ok", "DEV_MODE is off (SSH password randomized per instance)")


def check_secret(name, label, min_len=0, code_default=None):
    v = val(name, "")
    bad_defaults = {DEFAULTS.get(name, "__none__")}
    if code_default:
        bad_defaults.add(code_default)
    if not v:
        add("warn", f"{label} is not set (using the code default) - set it before real deploy")
    elif v in bad_defaults:
        add("fail", f"{label} is still the example value - change it to a real random value")
    elif min_len and len(v) < min_len:
        add("warn", f"{label} is short (should be >= {min_len} chars)")
    else:
        add("ok", f"{label} is set")


def check_db_passwords():
    for name, label in (("MYSQL_ROOT_PASSWORD", "MySQL root password"),
                        ("MYSQL_PASSWORD", "MySQL app-user password")):
        v = val(name, "")
        if v and v != DEFAULTS.get(name):
            add("ok", f"{label} changed from the example value")
        else:
            add("warn", f"{label} is still the example value - change before real deploy "
                        "(fine on a dev machine)")


def check_env_not_in_git():
    try:
        r = subprocess.run(
            ["git", "ls-files", ".env", "lab-manager/.env", "platform-backend/.env",
             "*.env"],
            cwd=BACKEND, capture_output=True, text=True, timeout=10,
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        add("warn", "could not run git (no git?) - verify .env is not committed yourself")
        return
    tracked = [x for x in r.stdout.splitlines() if x.strip()]
    if tracked:
        add("fail", f".env is tracked by git: {', '.join(tracked)} - remove it now "
                    "(git rm --cached <file>), it contains secrets")
    else:
        add("ok", ".env is not in git (safe)")


def check_gitignore():
    gi = BACKEND.parent / ".gitignore"
    if gi.exists() and ".env" in gi.read_text(encoding="utf-8", errors="ignore"):
        add("ok", ".gitignore already blocks .env")
    else:
        add("warn", ".gitignore does not block .env - add a '.env' line to be safe")


def check_mysql_exposed():
    compose = BACKEND / "docker-compose.db.yml"
    if compose.exists() and '"3306:3306"' in compose.read_text(encoding="utf-8", errors="ignore"):
        add("warn", "MySQL exposes port 3306 to the host - fine on a dev machine "
                    "but remove the ports 3306 line before a real server")
    else:
        add("ok", "MySQL does not expose port 3306 to the host")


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

    icon = {"ok": "[OK]  ", "warn": "[WARN]", "fail": "[FAIL]"}
    print("\n=== Security readiness check (MKTLAB) ===\n")
    for level, msg in results:
        print(f"  {icon[level]} {msg}")

    n_fail = sum(1 for lv, _ in results if lv == "fail")
    n_warn = sum(1 for lv, _ in results if lv == "warn")
    print(f"\nSummary: {n_fail} must-fix (FAIL)  |  {n_warn} should-review (WARN)\n")
    if n_fail:
        print("Not demo-ready yet - fix all FAIL items first")
    else:
        print("Key items passed (review WARN items before a real server)")
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
