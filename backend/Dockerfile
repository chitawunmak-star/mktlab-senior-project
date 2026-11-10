# ==========================================================================
# Cyber Range Lab — Monolithic Image (รวมหลาย challenge ในคอนเทนเนอร์เดียว)
#
# Challenges ที่รวมอยู่ในนี้:
#   1. sqli-login   (Web / SQL Injection)       -> port 5000
#   2. suid-privesc (OS / Privilege Escalation) -> port 22 (SSH)
#   3. stored-xss   (Web / Stored XSS)          -> port 5001
#   4. idor-files   (Web / IDOR)                 -> port 5002
#   +  cookie-admin 5003, source-secret 5004, sqli-union 5005, mass-assign 5006,
#      debug-leak 5007 (web) และ sudo-misconfig (OS ผ่าน terminal/SSH เหมือน suid-privesc)
# (ทุก container มี terminal ในเว็บผ่าน ttyd -> port 7681 ด้วย)
#
# แนวทางความปลอดภัยของตัวอิมเมจเอง (ไม่ใช่ช่องโหว่ของโจทย์):
#   - ใช้ multi-stage build: compile SUID binary ในสเตจแยกที่มี gcc
#     แล้วก๊อปปี้เฉพาะ binary ที่ compile แล้วเข้า final image
#     -> final image ไม่มี compiler ให้ผู้เรียนเอาไปช่วย exploit เพิ่ม
#   - SSH host key และรหัสผ่านไม่ bake ไว้ใน image ตอน build
#     -> generate ใหม่ตอน container start ผ่าน entrypoint.sh (ดู entrypoint.sh)
#   - PermitRootLogin ปิดเสมอ
# ==========================================================================

# ---------- Stage 1: Builder (มี gcc สำหรับ compile เท่านั้น) ----------
FROM python:3.12-slim AS builder

# ต้องมี libc6-dev ด้วย ไม่ใช่แค่ gcc:
#   gcc เพียวๆ บน debian-slim ไม่มี header ของ C standard library (stdlib.h, stdio.h)
#   header พวกนี้มากับ package libc6-dev — ขาดไปจะคอมไพล์ไม่ผ่าน
#   (libc6-dev อยู่แค่ใน builder stage นี้เท่านั้น ไม่ติดไป final image)
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc libc6-dev wget ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY challenges/suid-privesc/src/sysinfo.c /build/sysinfo.c
RUN gcc -o /build/sysinfo /build/sysinfo.c

# ----- ดาวน์โหลด ttyd (static binary) สำหรับ terminal ในเว็บ -----
# ttyd = โปรแกรมเล็กๆ ที่เสิร์ฟ shell ผ่าน WebSocket (ข้างในเป็น xterm.js)
# โหลดเป็น binary สำเร็จรูปในสเตจ builder นี้ แล้วค่อยก๊อปเข้า final image
# -> final image ไม่มี wget/compiler ติดไป (ปลอดภัยกว่า)
RUN wget -qO /build/ttyd \
      https://github.com/tsl0922/ttyd/releases/download/1.7.7/ttyd.x86_64 \
    && chmod +x /build/ttyd


# ---------- Stage 2: Final image (ไม่มี compiler) ----------
FROM python:3.12-slim

LABEL maintainer="senior-project-cyber-range"
LABEL description="Dynamic Cyber Range - Monolithic Lab Image"

# ติดตั้งเฉพาะ package ที่จำเป็นต่อการรันจริง (ไม่ติดตั้ง tool ที่ช่วย exploit ได้)
#   sudo = ใช้ในด่าน sudo-misconfig (กฎ sudo ถูกเปิดตอน start เฉพาะ container ของด่านนั้น)
RUN apt-get update && apt-get install -y --no-install-recommends \
        openssh-server \
        supervisor \
        sudo \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /run/sshd /var/log/supervisor

# ----- ผู้ใช้สำหรับ Challenge #1 (รัน Flask ด้วยสิทธิ์จำกัด) -----
RUN groupadd -r labuser && useradd -r -g labuser -d /app -s /sbin/nologin labuser

# ----- ผู้ใช้สำหรับ Challenge #2 (login ผ่าน SSH สิทธิ์ต่ำ) -----
RUN useradd -m -s /bin/bash player

WORKDIR /app

# --- ติดตั้ง dependency ของ Challenge #1 ---
COPY challenges/sqli-login/requirements.txt /app/challenges/sqli-login/requirements.txt
RUN pip install --no-cache-dir -r /app/challenges/sqli-login/requirements.txt
COPY challenges/sqli-login /app/challenges/sqli-login
RUN chown -R labuser:labuser /app/challenges/sqli-login

# --- ติดตั้งไฟล์ของ Challenge #3: Stored XSS (web, port 5001) ---
COPY challenges/stored-xss/requirements.txt /app/challenges/stored-xss/requirements.txt
RUN pip install --no-cache-dir -r /app/challenges/stored-xss/requirements.txt
COPY challenges/stored-xss /app/challenges/stored-xss
RUN chown -R labuser:labuser /app/challenges/stored-xss

# --- ติดตั้งไฟล์ของ Challenge #4: IDOR (web, port 5002) ---
COPY challenges/idor-files/requirements.txt /app/challenges/idor-files/requirements.txt
RUN pip install --no-cache-dir -r /app/challenges/idor-files/requirements.txt
COPY challenges/idor-files /app/challenges/idor-files
RUN chown -R labuser:labuser /app/challenges/idor-files

# --- ติดตั้งไฟล์ของ Challenge: cookie-admin (web, port 5003) ---
COPY challenges/cookie-admin/requirements.txt /app/challenges/cookie-admin/requirements.txt
RUN pip install --no-cache-dir -r /app/challenges/cookie-admin/requirements.txt
COPY challenges/cookie-admin /app/challenges/cookie-admin
RUN chown -R labuser:labuser /app/challenges/cookie-admin







# --- Challenge: source-secret (web, port 5004) ---
COPY challenges/source-secret/requirements.txt /app/challenges/source-secret/requirements.txt
RUN pip install --no-cache-dir -r /app/challenges/source-secret/requirements.txt
COPY challenges/source-secret /app/challenges/source-secret
RUN chown -R labuser:labuser /app/challenges/source-secret







# --- Challenge: sqli-union (web, port 5005) ---
COPY challenges/sqli-union/requirements.txt /app/challenges/sqli-union/requirements.txt
RUN pip install --no-cache-dir -r /app/challenges/sqli-union/requirements.txt
COPY challenges/sqli-union /app/challenges/sqli-union
RUN chown -R labuser:labuser /app/challenges/sqli-union

# --- Challenge: mass-assign (web, port 5006) ---
COPY challenges/mass-assign/requirements.txt /app/challenges/mass-assign/requirements.txt
RUN pip install --no-cache-dir -r /app/challenges/mass-assign/requirements.txt
COPY challenges/mass-assign /app/challenges/mass-assign
RUN chown -R labuser:labuser /app/challenges/mass-assign

# --- Challenge: debug-leak (web, port 5007) ---
COPY challenges/debug-leak/requirements.txt /app/challenges/debug-leak/requirements.txt
RUN pip install --no-cache-dir -r /app/challenges/debug-leak/requirements.txt
COPY challenges/debug-leak /app/challenges/debug-leak
RUN chown -R labuser:labuser /app/challenges/debug-leak

# NEW_CHALLENGE_INSTALL — new_challenge.py แทรกบล็อกติดตั้งด่านใหม่เหนือบรรทัดนี้ (อย่าลบ)

# --- ติดตั้งไฟล์ของ Challenge #2 ---
# เอา binary ที่ compile แล้วจาก builder stage มาติดตั้งพร้อม SUID bit
COPY --from=builder /build/sysinfo /usr/local/bin/sysinfo
RUN chown root:root /usr/local/bin/sysinfo && chmod 4755 /usr/local/bin/sysinfo

# สร้างไฟล์ flag ของ challenge #2 (อ่านได้เฉพาะ root เท่านั้น)
RUN echo "FLAG{suid_p4th_hij4ck_pr1v_3sc_s0_3asy}" > /root/flag.txt \
    && chmod 600 /root/flag.txt && chown root:root /root/flag.txt

# ปิด root login และ จำกัดสิทธิ์การตั้งค่า sshd พื้นฐาน
RUN sed -i 's/^#\?PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config \
    && sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication yes/' /etc/ssh/sshd_config

# --- ติดตั้ง ttyd (terminal ในเว็บ) จาก builder stage ---
COPY --from=builder /build/ttyd /usr/local/bin/ttyd
RUN chmod +x /usr/local/bin/ttyd

# --- ติดตั้ง config ของ supervisord ---
COPY supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# --- entrypoint script (generate host key + set password ตอน start) ---
COPY entrypoint.sh /entrypoint.sh
# ตัด \r (CRLF จาก Windows/git) ออก ไม่งั้น Linux รันสคริปต์ไม่ได้ -> container ดับทันที
RUN sed -i 's/\r$//' /entrypoint.sh /etc/supervisor/conf.d/supervisord.conf \
    && chmod +x /entrypoint.sh

EXPOSE 5000 5001 5002 22 7681

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
    CMD python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/healthz', timeout=2)" || exit 1

ENTRYPOINT ["/entrypoint.sh"]
