#!/usr/bin/env python3
"""
remove_challenge.py - remove a challenge from everywhere (inverse of new_challenge.py).

Removes the "code + wiring" in 6 places with one command:
    1. challenges/<id>/ folder
    2. docker_client.py       - CHALLENGE_PROFILES + CHALLENGE_WEB_PORT
    3. supervisord.conf       - [program:<id>]
    4. Dockerfile             - the challenge's COPY block
    5. platform-backend/catalog.py          - BUILTIN_PLAYABLE
    6. platform-backend/challenges_seed_data.py - the seed row for the challenge

Usage (run from the backend folder):
    python remove_challenge.py --id cookie-admin

Safe: skips any part that is already gone (re-runnable).

Note:
  - *** Does NOT touch the database *** - delete the challenges table row from
    the Admin page (click delete) or phpMyAdmin (DB = data, managed via the web).
  - After removal you must rebuild the image + restart Lab Manager
    (challenge code is baked into the image - without a rebuild the container
    still has the old challenge).
"""

import argparse
import importlib.util
import re
import shutil
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent
CHALLENGES_DIR = BACKEND / "challenges"
DOCKERFILE = BACKEND / "Dockerfile"
SUPERVISORD = BACKEND / "supervisord.conf"
DOCKER_CLIENT = BACKEND / "lab-manager" / "docker_client.py"
CATALOG = BACKEND / "platform-backend" / "catalog.py"
SEED_DATA = BACKEND / "platform-backend" / "challenges_seed_data.py"

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")


def rm_folder(cid: str):
    d = CHALLENGES_DIR / cid
    if d.exists():
        shutil.rmtree(d)
        print(f"  OK  removed folder challenges/{cid}/")
    else:
        print(f"  (skip: no folder challenges/{cid}/)")


def strip_lines(path: Path, keep_line) -> int:
    """Remove lines where keep_line(line) is False. Return count removed."""
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    out = [ln for ln in lines if keep_line(ln)]
    removed = len(lines) - len(out)
    if removed:
        path.write_text("".join(out), encoding="utf-8")
    return removed


def clean_docker_client(cid: str):
    # remove the dict key "<id>": line in both CHALLENGE_PROFILES and CHALLENGE_WEB_PORT
    pat = re.compile(r'^\s*"' + re.escape(cid) + r'"\s*:')
    n = strip_lines(DOCKER_CLIENT, lambda ln: not pat.match(ln))
    print(f"  OK  docker_client.py: removed {n} line(s)" if n else
          f"  (skip docker_client.py: {cid} not found)")


def clean_supervisord(cid: str):
    lines = SUPERVISORD.read_text(encoding="utf-8").splitlines(keepends=True)
    prog = f"[program:{cid}]"
    try:
        i = next(idx for idx, ln in enumerate(lines) if ln.strip() == prog)
    except StopIteration:
        print(f"  (skip supervisord.conf: {prog} not found)")
        return
    start = i
    # include the preceding "; ---" comment header if present
    if start > 0 and lines[start - 1].lstrip().startswith(";"):
        start -= 1
    # remove forward until the end of the block (the stderr_logfile line)
    end = i
    while end < len(lines) and not lines[end].startswith("stderr_logfile"):
        end += 1
    end += 1  # include the stderr_logfile line
    # eat one trailing blank line
    if end < len(lines) and lines[end].strip() == "":
        end += 1
    del lines[start:end]
    SUPERVISORD.write_text("".join(lines), encoding="utf-8")
    print(f"  OK  supervisord.conf: removed [program:{cid}] block")


def clean_dockerfile(cid: str):
    lines = DOCKERFILE.read_text(encoding="utf-8").splitlines(keepends=True)
    ref = re.compile(r"challenges/" + re.escape(cid) + r"(?![\w-])")
    head = re.compile(r"Challenge:\s*" + re.escape(cid) + r"(?![\w-])")
    out, removed = [], 0
    for ln in lines:
        if ref.search(ln) or head.search(ln):
            removed += 1
            continue
        out.append(ln)
    if removed:
        DOCKERFILE.write_text("".join(out), encoding="utf-8")
        print(f"  OK  Dockerfile: removed {removed} line(s) for {cid}")
    else:
        print(f"  (skip Dockerfile: {cid} not found)")


def clean_builtin_playable(cid: str):
    text = CATALOG.read_text(encoding="utf-8")
    m = re.search(r"BUILTIN_PLAYABLE\s*=\s*\{([^}]*)\}", text)
    if not m:
        print("  (skip catalog.py: BUILTIN_PLAYABLE not found)")
        return
    members = [x for x in re.findall(r'"([^"]+)"', m.group(1)) if x != cid]
    new_set = "BUILTIN_PLAYABLE = {" + ", ".join(f'"{x}"' for x in members) + "}"
    CATALOG.write_text(text[:m.start()] + new_set + text[m.end():], encoding="utf-8")
    print(f"  OK  catalog.py: removed {cid} from BUILTIN_PLAYABLE")


def clean_seed_data(cid: str):
    if not SEED_DATA.exists():
        print("  (skip challenges_seed_data.py: file missing)")
        return
    # load CHALLENGES from the file (pure data, no db import)
    spec = importlib.util.spec_from_file_location("_seed", SEED_DATA)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rows = [r for r in mod.CHALLENGES if r[0] != cid]
    if len(rows) == len(mod.CHALLENGES):
        print(f"  (skip challenges_seed_data.py: {cid} not found)")
        return
    header = (
        '"""\n'
        "challenges_seed_data.py - seed data for the challenge catalog (committed to git)\n\n"
        "*** This file is auto-generated - do not edit by hand ***\n"
        "Add/edit challenges via the Admin page, then run: python export_challenges.py\n\n"
        "(id, title, category, difficulty, description, available, sort_order, image_url)\n"
        '"""\n\nCHALLENGES = [\n'
    )
    body = "".join("    " + repr(tuple(r)) + ",\n" for r in rows) + "]\n"
    SEED_DATA.write_text(header + body, encoding="utf-8")
    print(f"  OK  challenges_seed_data.py: removed row {cid}")


def main():
    ap = argparse.ArgumentParser(description="Remove a challenge from everywhere")
    ap.add_argument("--id", required=True, help="challenge id to remove")
    args = ap.parse_args()
    cid = args.id.strip().lower()
    if not ID_RE.match(cid):
        print("[ERROR] invalid id")
        sys.exit(1)

    for p in (DOCKERFILE, SUPERVISORD, DOCKER_CLIENT, CATALOG):
        if not p.exists():
            print(f"[ERROR] {p} not found - run from the backend folder")
            sys.exit(1)

    print(f"\nRemoving challenge: {cid}\n")
    rm_folder(cid)
    clean_docker_client(cid)
    clean_supervisord(cid)
    clean_dockerfile(cid)
    clean_builtin_playable(cid)
    clean_seed_data(cid)

    print(f"""
DONE - code + wiring for "{cid}" removed.

Next steps:
  1. Delete the DB row: Admin -> Challenges -> {cid} -> delete (if not done yet)
  2. Rebuild image:  docker build -t cyber-range-lab:dev .
  3. Restart Lab Manager (Ctrl+C then python api.py) + Platform
""")


if __name__ == "__main__":
    main()
