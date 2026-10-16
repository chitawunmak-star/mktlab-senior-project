# Cyber Range Lab — Senior Project

Dynamic Cyber Range (ส่วน Lab/Target) — รันแยกจาก Web Platform หลักของเพื่อนในทีม

## โครงสร้างโปรเจค

```
cyber-range-lab/
├── Dockerfile              # Multi-stage build รวมทุก challenge เป็น image เดียว (monolithic)
├── docker-compose.yml      # สำหรับทดสอบรัน local ระหว่างพัฒนา
├── supervisord.conf        # คุมหลาย process (web app + sshd) พร้อมกันในคอนเทนเนอร์เดียว
├── entrypoint.sh           # generate ssh host key / ตั้งรหัสผ่านใหม่ทุกครั้งที่ container start
└── challenges/
    ├── sqli-login/              # Challenge #1: SQL Injection (Web, Easy) -> port 5000
    │   ├── app.py
    │   ├── requirements.txt
    │   └── templates/login.html
    └── suid-privesc/            # Challenge #2: SUID Privesc (OS, Easy-Medium) -> port 22
        ├── src/sysinfo.c
        └── README_CHALLENGE.md  # โจทย์ + solution (ไว้เช็คเองว่ายัง solve ได้)
```

## วิธี build และรันทดสอบ (ต้องมี Docker บนเครื่องของคุณ)

```bash
cd cyber-range-lab
docker compose up --build
```

- Challenge #1 (Web): เปิดเบราว์เซอร์ไปที่ `http://localhost:5000`
- Challenge #2 (OS): `ssh player@localhost -p 2222` (password: `player123`)

## วิธีทดสอบว่าช่องโหว่ทำงานถูกต้อง

### Challenge #1 — SQL Injection
กรอกฟอร์ม login:
- Username: `admin' --`
- Password: (ใส่อะไรก็ได้ เช่น `x`)

Query ที่เกิดขึ้นจริงด้านหลังบ้านจะกลายเป็น:
```sql
SELECT * FROM users WHERE username = 'admin' --' AND password = 'x'
```
เครื่องหมาย `--` ใน SQL คือ comment ทำให้เงื่อนไขการเช็ค password ถูกตัดทิ้งไป ระบบจึงเข้าใจว่า login สำเร็จในฐานะ `admin` และแสดง flag ออกมา

### Challenge #2 — SUID Privilege Escalation
ดูขั้นตอนเต็มใน `challenges/suid-privesc/README_CHALLENGE.md` (มีทั้งโจทย์ที่จะโชว์ผู้เรียน และ solution สำหรับทีมพัฒนาเช็คเอง)

## หมายเหตุด้านความปลอดภัยที่ตั้งใจใส่ไว้ (สำคัญมากสำหรับเขียนในเล่มโปรเจค)

| สิ่งที่ทำ | เหตุผล |
|---|---|
| รันด้วย non-root user (`labuser`) สำหรับ web challenge | ป้องกันไม่ให้ช่องโหว่ยกระดับเป็นการควบคุม container ทั้งตัว |
| ใช้ base image `python:3.12-slim` | ลด attack surface, ไม่มี tool ที่ใช้ pivot/download ได้ง่าย |
| Multi-stage build (gcc อยู่แค่ builder stage) | final image ไม่มี compiler ให้ผู้เรียนเอาไปช่วย exploit เพิ่ม |
| SSH host key generate ตอน container start (ไม่ bake ใน image) | ป้องกัน key ซ้ำกันข้าม instance ซึ่งเสี่ยง MITM |
| `PermitRootLogin no` ใน sshd_config | ปิดทางเข้า root ตรงๆ ผ่าน SSH |
| รหัสผ่าน challenge ตั้งผ่าน env var ตอน start | รองรับ randomize ต่อ instance ใน step Lab Manager |
| FLAG มาจาก environment variable (challenge #1) / ไฟล์แยกต่อ challenge | แยก flag ชัดเจนต่อหัวข้อ ไม่ปนกัน |
| มี `/healthz` endpoint | ให้ Lab Manager เช็คได้ว่า container พร้อมใช้งานหรือยัง |
| จำกัด CPU/Memory ใน compose | ฝึกคิดเรื่อง resource exhaustion ตั้งแต่ตอนทดสอบ local |

## ข้อจำกัดที่ต้องระบุใน scope ของเล่มจบ

Container แชร์ kernel กับ host เสมอ ดังนั้น challenge ประเภท "OS-level" ในโปรเจคนี้
จะเป็นแนว **misconfiguration** (SUID, weak sudo, cron, PATH hijack ฯลฯ) เท่านั้น
**ไม่รองรับ kernel exploit จริง** (เช่น Dirty COW) ซึ่งต้องใช้ VM เต็มรูปแบบแทน

## Lab Manager (Step 3) — คุม Docker ด้วยโค้ด

โฟลเดอร์ `lab-manager/` คือส่วนที่สั่ง Docker สร้าง/ลบ container ต่อ user แบบอัตโนมัติ
(แทนการพิมพ์ `docker run` เอง) ทำให้ระบบรองรับหลายคนพร้อมกันได้จริง

```
lab-manager/
├── docker_client.py    # ชั้นห่อ Docker Engine API (start/stop/list/cleanup)
├── cli_test.py         # เครื่องมือทดสอบจาก command line
└── requirements.txt    # docker-py
```

### วิธีทดสอบ (ต้อง build image หลักไว้ก่อน)

```bash
# 1. build image ของ lab ก่อน (จาก root ของโปรเจค)
docker build -t cyber-range-lab:dev .

# 2. ติดตั้ง dependency ของ lab-manager
cd lab-manager
pip install -r requirements.txt

# 3. สั่งสร้าง lab ให้ user ทดสอบ 1 คน
python cli_test.py start sqli-login u001
#   -> จะได้ container ใหม่ พร้อม port สุ่ม และ flag สุ่มเฉพาะ instance

python cli_test.py list              # ดู lab ที่รันอยู่
python cli_test.py stop <id>         # หยุด lab
python cli_test.py cleanup           # ลบทั้งหมด (reset)
```

### ความปลอดภัยที่ฝังไว้ในชั้นนี้

| สิ่งที่ทำ | เหตุผล |
|---|---|
| สุ่ม flag + รหัสผ่านใหม่ต่อ instance | กันการแชร์เฉลย/รหัสผ่านข้ามคน |
| จำกัด mem/CPU/pids ทุก container | กัน 1 คนกิน resource หมดเครื่อง + fork bomb |
| `no-new-privileges` | กันการยกระดับสิทธิ์เพิ่มระหว่างรัน |
| ติด label `managed_by=cyber-range-lab` | ตามเก็บกวาด container ได้แม่นยำ ไม่ไปโดนของอื่น |

## สถานะปัจจุบัน / Roadmap

- [x] Step 1: ออกแบบสถาปัตยกรรม 2 เลเยอร์
- [x] Step 2: Challenge #1 — SQLi-login (Web) ✅
- [x] Step 2: Challenge #2 — SUID-privesc (OS) ✅ พร้อม supervisord คุมหลาย process
- [x] Step 3: Docker Engine API — docker_client.py (start/stop/list/cleanup) ✅
- [x] Step 4: REST API (Flask) + timeout อัตโนมัติ + verify flag ✅ **อยู่ตรงนี้**
  - `lab-manager/api.py` — REST API ห่อ LabManager
  - `lab-manager/API.md` — เอกสาร API contract สำหรับทีม Dashboard
  - endpoints: POST/GET/DELETE /labs, POST /labs/<id>/verify, GET /health
  - background reaper เก็บ lab หมดอายุทุก 60 วิ (timeout อัตโนมัติ)
- [x] Step 5: Networking & Isolation ✅ **อยู่ตรงนี้**
  - แยก Docker network ต่อ instance (กัน Lab-to-Lab) ✅
  - `cap_drop=ALL` + เพิ่มกลับเฉพาะที่จำเป็น (กัน Lab-to-Host) ✅
  - cleanup ลบ network ขยะอัตโนมัติ (stop/cleanup/reap) ✅
  - Lab-to-Internet (egress filtering ด้วย iptables) = future work
    *(ไม่ใช้ internal=true เพราะมันตัด port เข้า lab ด้วย)*
- [x] Step 6: เชื่อมต่อ API กับ Dashboard ✅ **เสร็จครบทุก step!**
  - เพิ่ม CORS ใน API ให้หน้าเว็บเรียกข้าม origin ได้
  - `demo-dashboard/index.html` — หน้าเว็บตัวอย่างเรียก API จริง
    (start/list/stop/verify flag) ใช้ demo + เป็นต้นแบบให้เพื่อน
  - ฝั่ง Dashboard ตัวจริงเพื่อนทำต่อโดยใช้ `lab-manager/API.md` เป็นสัญญา

---

## 🎉 สรุป: ระบบครบทุกส่วนแล้ว

ตอนนี้มีครบ end-to-end:
1. **Vulnerable Image** (challenges/) — 2 challenge พร้อมเล่น
2. **Lab Manager** (lab-manager/) — คุม Docker + REST API + timeout + verify flag
3. **Isolation** — แยก network ต่อ instance + cap_drop
4. **Demo Dashboard** (demo-dashboard/) — ตัวอย่างเรียก API end-to-end

### งานในอนาคต (future work — เขียนลงเล่มได้)
- เพิ่ม challenge อีก (XSS, IDOR, SSRF)
- Lab-to-Internet egress filtering ด้วย iptables
- Dashboard ตัวจริง (login, user management, scoreboard) — ทีมเพื่อน
- Auth ที่แข็งแรงกว่า API key (JWT, rate limiting) ถ้าเปิดสู่สาธารณะ
