#!/usr/bin/env bash
# ==========================================================================
# update.sh — อัปเดตเว็บ MKTLAB บนเซิร์ฟเวอร์จากไฟล์ zip ของโปรเจกต์
#
# วิธีใช้ (บนเซิร์ฟเวอร์):
#   bash /opt/mktlab/deploy/update.sh /root/<ไฟล์โปรเจกต์>.zip
#
# สิ่งที่สคริปต์ทำให้อัตโนมัติ:
#   1. สำรองฐานข้อมูล + โค้ดเดิม  -> /root/backups/
#   2. แตก zip ทับโค้ดเดิม (ไม่แตะ .env / รหัสผ่านบนเซิร์ฟเวอร์)
#   3. รัน SQL migration ใหม่ (migrate_*.sql ที่ยังไม่เคยรัน) ครั้งเดียวต่อไฟล์
#   4. ติดตั้ง Python package ของ backend ทั้ง 2 ตัว
#   5. build image ด่านใหม่ เฉพาะเมื่อโค้ดด่าน/Dockerfile เปลี่ยน
#   6. build หน้าเว็บ (Next.js) แล้ว restart ทุกบริการ + เช็กสุขภาพ
#
# ไม่รันไฟล์ seed_*/set_*/backfill_* ให้ (จะทับข้อมูลที่ admin แก้ในเว็บ) — รันเองเมื่อจำเป็น
# ==========================================================================
set -euo pipefail

ZIP="${1:-}"
APP="${MKTLAB_DIR:-/opt/mktlab}"
BK="${MKTLAB_BACKUP_DIR:-/root/backups}"
TS=$(date +%Y%m%d-%H%M%S)
STATE="$APP/.applied-migrations"

if [[ -z "$ZIP" || ! -f "$ZIP" ]]; then
  echo "ใช้: bash $0 /root/<ไฟล์โปรเจกต์>.zip"; exit 1
fi
step() { echo; echo "==> $*"; }

# ---------- 1) สำรองข้อมูล ----------
step "สำรองฐานข้อมูลและโค้ดเดิม -> $BK"
mkdir -p "$BK"
set -a; . "$APP/backend/.env"; set +a
docker exec -e MYSQL_PWD="$MYSQL_ROOT_PASSWORD" cyber_range_mysql \
  mysqldump -uroot --single-transaction --default-character-set=utf8mb4 "$MYSQL_DATABASE" \
  | gzip > "$BK/db-$TS.sql.gz"
tar -czf "$BK/code-$TS.tgz" -C "$APP" --exclude=node_modules --exclude=.next \
  --exclude='venv-*' backend frontend
ls -1t "$BK"/db-*.sql.gz   | tail -n +15 | xargs -r rm -f   # เก็บไว้ 14 ชุดล่าสุด
ls -1t "$BK"/code-*.tgz    | tail -n +15 | xargs -r rm -f
echo "   db-$TS.sql.gz, code-$TS.tgz"

# ---------- 2) แตกไฟล์ใหม่ ----------
step "แตกไฟล์ $ZIP"
NEW=$(mktemp -d)
unzip -q "$ZIP" -d "$NEW"
SRC="$NEW"
[[ -d "$SRC/backend" ]] || SRC=$(dirname "$(find "$NEW" -maxdepth 2 -type d -name backend | head -1)")
[[ -d "$SRC/backend" && -d "$SRC/frontend" ]] || { echo "zip นี้ไม่มีโฟลเดอร์ backend/frontend"; exit 1; }
# ทิ้งของที่ห้ามทับบนเซิร์ฟเวอร์ (รหัสผ่าน/ค่าตั้ง/ไฟล์ build ของเครื่อง dev)
rm -rf "$SRC/frontend/node_modules" "$SRC/frontend/.next" "$SRC/backend/.pytest_cache"
rm -f  "$SRC/backend/.env" "$SRC/backend/platform.env" "$SRC/backend/lab.env" "$SRC"/frontend/.env*
find "$SRC" -name __pycache__ -type d -prune -exec rm -rf {} +

lab_hash() { (cd "$1/backend" && find challenges Dockerfile entrypoint.sh supervisord.conf -type f -print0 2>/dev/null \
  | sort -z | xargs -0 sha1sum | sha1sum | cut -c1-12); }
lock_hash() { sha1sum "$1/frontend/package-lock.json" 2>/dev/null | cut -c1-12; }
OLD_LAB=$(lab_hash "$APP"); OLD_LOCK=$(lock_hash "$APP")

cp -a "$SRC"/. "$APP"/
rm -rf "$NEW"

# ---------- 3) SQL migration ใหม่ ----------
step "SQL migration"
touch "$STATE"
ran=0
for f in "$APP"/backend/database/migrate_*.sql; do
  name=$(basename "$f")
  grep -qx "$name" "$STATE" && continue
  echo "   รัน $name"
  docker exec -i -e MYSQL_PWD="$MYSQL_ROOT_PASSWORD" cyber_range_mysql \
    mysql -uroot --force --default-character-set=utf8mb4 "$MYSQL_DATABASE" < "$f" 2>&1 \
    | grep -v "Using a password" | grep -v "Duplicate column" || true
  echo "$name" >> "$STATE"; ran=1
done
[[ $ran == 1 ]] || echo "   ไม่มี migration ใหม่"

# ---------- 4) Python packages ----------
step "ติดตั้ง Python packages"
"$APP/venv-platform/bin/pip" install -q -r "$APP/backend/platform-backend/requirements.txt"
"$APP/venv-lab/bin/pip"      install -q -r "$APP/backend/lab-manager/requirements.txt"

# ---------- 5) image ด่าน ----------
if [[ "$(lab_hash "$APP")" != "$OLD_LAB" ]]; then
  step "โค้ดด่านเปลี่ยน -> build image cyber-range-lab:dev (อาจใช้หลายนาที)"
  (cd "$APP/backend" && docker build -q -t cyber-range-lab:dev .)
else
  step "โค้ดด่านไม่เปลี่ยน -> ข้ามการ build image"
fi

# ---------- 6) หน้าเว็บ ----------
cd "$APP/frontend"
if [[ ! -d node_modules || "$(lock_hash "$APP")" != "$OLD_LOCK" ]]; then
  step "package-lock เปลี่ยน -> npm ci"
  npm ci --no-audit --no-fund
fi
step "build หน้าเว็บ"
if ! npm run build; then
  echo
  echo "!! build หน้าเว็บไม่ผ่าน — เว็บอาจยังเป็นเวอร์ชันเก่าหรือเสีย"
  echo "   ย้อนกลับโค้ดเดิม:  tar -xzf $BK/code-$TS.tgz -C $APP && cd $APP/frontend && npm run build && systemctl restart mktlab-web"
  exit 1
fi

step "restart บริการ"
systemctl restart mktlab-lab mktlab-platform mktlab-web
sleep 5
ok=1
curl -fs http://127.0.0.1:8000/health >/dev/null && echo "   lab-manager  OK" || { echo "   lab-manager  FAIL"; ok=0; }
curl -fs http://127.0.0.1:8001/health >/dev/null && echo "   platform     OK" || { echo "   platform     FAIL"; ok=0; }
code=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1/login); [[ $code == 200 ]] && echo "   web          OK" || { echo "   web          FAIL ($code)"; ok=0; }

echo
if [[ $ok == 1 ]]; then
  echo "อัปเดตเสร็จ ✓  (สำรองไว้ที่ $BK/*-$TS.*)"
else
  echo "มีบริการไม่ขึ้น ดู log:  journalctl -u mktlab-platform -u mktlab-lab -u mktlab-web -n 40 --no-pager"
  exit 1
fi
