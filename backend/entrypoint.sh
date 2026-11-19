#!/bin/bash
# ==========================================================================
# entrypoint.sh — สคริปต์ที่รันเป็นอย่างแรก ทุกครั้งที่ห้องแล็บ (container) เริ่มทำงาน
#
# ใครสั่งให้รัน: Dockerfile บรรทัดสุดท้าย ENTRYPOINT ["/entrypoint.sh"]
#
# หลักการ: ทุกห้องสร้างจาก image เดียวกัน สคริปต์นี้คือจุดที่ทำให้แต่ละห้อง "ไม่เหมือนกัน"
#   โดยอ่านค่า 3 ตัวที่ Lab Manager ส่งเข้ามาตอนสร้างห้อง (docker_client.py -> environment)
#     CHALLENGE_FLAG           flag ที่สุ่มให้ห้องนี้
#     SUID_CHALLENGE_PASSWORD  รหัสผ่านของ user player
#     CHALLENGE_ID             ห้องนี้เป็นด่านอะไร
#   แล้วตั้งค่าห้องตามนั้น จากนั้นส่งต่อให้ supervisord เปิดโปรแกรมทั้งหมดในห้อง
#
# ทำไมไม่ตั้งค่าพวกนี้ไว้ใน image ตอน build:
#   ถ้าใส่ไว้ใน image ทุกห้องจะได้ flag / รหัส / กุญแจ SSH ชุดเดียวกันหมด
# ==========================================================================

# ถ้าคำสั่งไหนพัง ให้หยุดทั้งสคริปต์ทันที
#   ยอมให้ห้องดับไปเลย ดีกว่าเปิดขึ้นมาแบบตั้งค่าไม่ครบ (เช่น ไม่มีรหัสผ่าน)
#   ห้องที่ดับจะมีสถานะ exited แล้วภารโรง (reap_expired) จะมาเก็บให้
set -e

# 1) เตรียมโฟลเดอร์ที่โปรแกรม SSH (sshd) ต้องใช้
#    sshd ไม่ยอมเปิดถ้าไม่มี /run/sshd
#    และโฟลเดอร์ /run ถูกล้างทุกครั้งที่ห้องเริ่ม จึงต้องสร้างใหม่ตรงนี้ทุกครั้ง
mkdir -p /run/sshd
chmod 0755 /run/sshd

# 2) สร้างกุญแจประจำเครื่องของ SSH (host key) ถ้ายังไม่มี
#    [ ! -f ไฟล์ ] = "ถ้าไฟล์นี้ไม่มีอยู่"
#    แต่ละห้องได้กุญแจของตัวเอง ไม่ซ้ำกับห้องอื่น
if [ ! -f /etc/ssh/ssh_host_rsa_key ]; then
    ssh-keygen -A
fi

# 3) ตั้งรหัสผ่านของ user player (ผู้เล่นใช้ login SSH ในด่าน OS)
#    ${X:-ค่าสำรอง} = ถ้า X มีค่าใช้ค่า X ถ้าว่างใช้ค่าสำรอง
#    Lab Manager ส่งรหัสมาเสมอ ค่าสำรอง player123 ไว้ใช้ตอนรันห้องเองด้วยมือ
#    echo "player:รหัส" | chpasswd = ส่งข้อความ "ชื่อ:รหัส" ให้ chpasswd ไปตั้งรหัส
PLAYER_PASSWORD="${SUID_CHALLENGE_PASSWORD:-player123}"
echo "player:${PLAYER_PASSWORD}" | chpasswd

# 3.5) เขียน flag ของห้องนี้ลงไฟล์ /root/flag.txt
#      [ -n "..." ] = "ถ้าค่านี้ไม่ว่าง" (= Lab Manager ส่ง flag มา)
#      > = เขียนลงไฟล์ ทับ flag ตายตัวที่ Dockerfile ใส่ไว้ตอน build
#      เหตุผล: flag ในไฟล์ต้องตรงกับเฉลยบนป้ายของห้อง ไม่งั้นผู้เล่นหาเจอแล้วส่งไปจะไม่ถูก
#      chmod 600 + chown root = มีแค่ root ที่อ่านได้
#        ผู้เล่น (player) ต้องยกระดับสิทธิ์เป็น root ให้ได้ก่อน นี่คือโจทย์ของด่าน OS
if [ -n "${CHALLENGE_FLAG:-}" ]; then
    echo "${CHALLENGE_FLAG}" > /root/flag.txt
    chmod 600 /root/flag.txt
    chown root:root /root/flag.txt
fi

# 3.6) เปิดช่องโหว่ของด่าน OS เฉพาะห้องของด่านนั้น
#      หลักการ: image เดียวมีทุกด่านอยู่ข้างใน ถ้าช่องโหว่ของด่านหนึ่งเปิดอยู่ทุกห้อง
#      ผู้เล่นด่านอื่นจะใช้เป็นทางลัดไปเป็น root ได้ จึงเปิดเฉพาะห้องที่ตรงกับ CHALLENGE_ID
CHALLENGE_ID="${CHALLENGE_ID:-}"

# ด่าน sudo-misconfig: กฎ sudo ที่ตั้งพลาด (ให้ player รัน find เป็น root ได้โดยไม่ใส่รหัส)
#   ลบกฎทิ้งก่อนเสมอ แล้วค่อยสร้างใหม่ถ้าห้องนี้เป็นด่าน sudo-misconfig
#   chmod 0440 = อ่านได้อย่างเดียว เป็นสิทธิ์มาตรฐานของไฟล์กฎ sudo (ถ้าใครก็แก้ได้ sudo จะไม่ยอมใช้)
rm -f /etc/sudoers.d/sudo-misconfig
if [ "$CHALLENGE_ID" = "sudo-misconfig" ]; then
    printf '%s\n' 'Defaults:player !lecture' 'player ALL=(root) NOPASSWD: /usr/bin/find' \
        > /etc/sudoers.d/sudo-misconfig
    chmod 0440 /etc/sudoers.d/sudo-misconfig
fi

# ด่าน suid-privesc: โปรแกรม sysinfo ถูกตั้ง SUID ไว้ตอน build (รันแล้วได้สิทธิ์ root)
#   ห้องของด่านอื่นถอด SUID ออก (chmod u-s) ไม่ให้ใช้เป็นทางลัด
#   ถ้าไม่มี CHALLENGE_ID เลย (Lab Manager รุ่นเก่า) คงไว้เหมือนเดิม ด่านเดิมจะได้ไม่พัง
if [ -n "$CHALLENGE_ID" ] && [ "$CHALLENGE_ID" != "suid-privesc" ]; then
    chmod u-s /usr/local/bin/sysinfo
fi

# 4) ทดสอบไฟล์ตั้งค่าของ sshd ก่อน (-t = โหมดทดสอบ ไม่ได้เปิดจริง)
#    ถ้าไฟล์ตั้งค่าพัง จะเห็น error ชัดๆ ตรงนี้ และ set -e จะหยุดสคริปต์
/usr/sbin/sshd -t

echo "[entrypoint] /run/sshd ready, host keys ready, password set, sshd config OK — starting supervisord..."

# 5) ส่งต่อให้ supervisord เปิดโปรแกรมทั้งหมดในห้อง (ดู supervisord.conf)
#    เว็บด่านทั้ง 8 ตัว (พอร์ต 5000-5007) + sshd (22) + ttyd เทอร์มินัลบนเว็บ (7681)
#    exec = ให้ supervisord ทำงานแทนสคริปต์นี้ไปเลย (เป็นโปรแกรมหลักของห้อง)
#    supervisord ดับเมื่อไหร่ ห้องก็ดับ
exec /usr/bin/supervisord -c /etc/supervisor/conf.d/supervisord.conf
