#!/usr/bin/env python3
"""
remove_challenge.py - remove a challenge from everywhere (inverse of new_challenge.py).

The unwiring logic now lives in challenge_scaffold.py (shared). This CLI also
cleans the git-committed seed row (challenges_seed_data.py), which the web
rollback path does not touch.

Usage (run from the backend folder):
    python remove_challenge.py --id cookie-admin

Note:
  - *** Does NOT touch the database *** - delete the row from the Admin page.
  - After removal you must rebuild the image + restart Lab Manager.
"""

import argparse
import importlib.util
import sys
from pathlib import Path

from challenge_scaffold import unscaffold_challenge, ScaffoldError, ID_RE

BACKEND = Path(__file__).resolve().parent
SEED_DATA = BACKEND / "platform-backend" / "challenges_seed_data.py"


def clean_seed_data(cid: str):
    if not SEED_DATA.exists():
        print("  (skip challenges_seed_data.py: file missing)")
        return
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

    print(f"\nRemoving challenge: {cid}\n")
    try:
        unscaffold_challenge(cid)
        print("  OK  unwired folder + Dockerfile + supervisord.conf + docker_client.py + catalog.py")
    except ScaffoldError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)
    clean_seed_data(cid)
    print("\nDone. Rebuild the image + restart Lab Manager to apply.")


if __name__ == "__main__":
    main()
