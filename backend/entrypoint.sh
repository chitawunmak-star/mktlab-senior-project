#!/bin/bash
# ==========================================================================
# รันทุกครั้งที่ container start (ก่อน supervisord)
#
# เหตุผลที่ต้องทำตรงนี้ ไม่ bake ไว้ใน image ตอน build:
#   1. SSH host key ต้องไม่ซ้ำกันข้าม instance (ป้องกัน MITM ข้าม user)
#   2. รหัสผ่านของ challenge ควร randomize ได้ต่อ instance ในอนาคต
#      (ตอนนี้ default ไว้ก่อน รองรับ override ผ่าน env var โดย Lab Manager)
# ==========================================================================
set -e

# 1) เตรียม privilege separation directory ของ sshd
#    *** จุดนี้สำคัญมาก ***: บน Debian/Ubuntu รุ่นใหม่ sshd จะ "ไม่ยอมสตาร์ท"
#    ถ้าไม่มี /run/sshd โดยจะฟ้อง "Missing privilege separation directory"
#    และ /run (= /var/run) เป็น tmpfs ที่ถูกล้างทุกครั้งที่ container start
#    จึงต้องสร้างใหม่ตรงนี้ทุกครั้ง ไม่ใช่สร้างตอน build
mkdir -p /run/sshd
chmod 0755 /run/sshd

# 2) Generate SSH host keys ใหม่ทุกครั้ง ถ้ายังไม่มี
if [ ! -f /etc/ssh/ssh_host_rsa_key ]; then
    ssh-keygen -A
fi

# 3) ตั้งรหัสผ่านผู้เล่นสำหรับ challenge #2 (SUID-privesc)
#    ดึงจาก env var ถ้า Lab Manager ส่งมา ไม่งั้นใช้ default สำหรับทดสอบ local
PLAYER_PASSWORD="${SUID_CHALLENGE_PASSWORD:-player123}"
echo "player:${PLAYER_PASSWORD}" | chpasswd

# 3.5) เขียน flag ต่อ instance ลงไฟล์ของ challenge SUID
#      Lab Manager สุ่ม flag ไม่ซ้ำต่อ instance แล้วส่งมาทาง env CHALLENGE_FLAG
#      -> เขียนทับ flag ตายตัวที่ bake ไว้ตอน build เพื่อให้ flag ในไฟล์ "ตรงกับ
#         ที่ระบบตรวจ" (ไม่งั้น user อ่าน flag จากไฟล์ไปส่งแล้วระบบบอกไม่ถูก)
if [ -n "${CHALLENGE_FLAG:-}" ]; then
    echo "${CHALLENGE_FLAG}" > /root/flag.txt
    chmod 600 /root/flag.txt
    chown root:root /root/flag.txt
fi

# 4) ตรวจว่า config ของ sshd ถูกต้องก่อนส่งต่อให้ supervisord
#    (-t = test mode; ถ้า config พัง จะได้เห็น error ชัดๆ ตรงนี้เลย)
/usr/sbin/sshd -t

echo "[entrypoint] /run/sshd ready, host keys ready, password set, sshd config OK — starting supervisord..."

# 5) ส่งต่อให้ supervisord คุม process ที่เหลือทั้งหมด
exec /usr/bin/supervisord -c /etc/supervisor/conf.d/supervisord.conf
