#!/usr/bin/env python3
"""
new_challenge.py - scaffold a new "web" challenge and auto-wire it in (CLI).

The wiring logic now lives in challenge_scaffold.py (shared with the Admin
"upload script" feature). This script is a thin CLI wrapper around it.

Usage (run from the backend folder):
    python new_challenge.py --id csrf-transfer --title "CSRF demo" --category CSRF
    # a free port is picked automatically

    python new_challenge.py --id csrf-transfer --port 5003 \
        --title "CSRF demo" --category CSRF

After this you must rebuild the image + restart Lab Manager
(or use the Admin upload page which does the build for you).
"""

import argparse
import sys

from challenge_scaffold import scaffold_challenge, ScaffoldError


def main():
    ap = argparse.ArgumentParser(description="Scaffold a new web challenge and auto-wire it")
    ap.add_argument("--id", required=True, help="challenge id (a-z 0-9 and -)")
    ap.add_argument("--port", type=int, default=0, help="internal web port (blank = auto)")
    ap.add_argument("--title", default="", help="challenge title")
    ap.add_argument("--category", default="", help="category, e.g. CSRF")
    args = ap.parse_args()

    try:
        result = scaffold_challenge(
            args.id, port=args.port, title=args.title, category=args.category,
        )
    except ScaffoldError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)

    cid = args.id.strip().lower()
    print(f"\nOK  created challenge '{cid}' on web port {result['port']}")
    print("  wrote challenges/%s/ + wired Dockerfile, supervisord.conf, docker_client.py, catalog.py" % cid)
    print("\nNext steps:")
    print("  1. docker build -t cyber-range-lab:dev .   (rebuild the image)")
    print("  2. restart Lab Manager (python lab-manager/api.py)")
    print("  3. seed/enable the challenge in the catalog (Admin page)")


if __name__ == "__main__":
    main()
