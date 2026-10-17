# MKTLAB — คู่มือติดตั้งและใช้งาน

Cyber Range สำหรับฝึกเจาะระบบ (แนว TryHackMe/HackTheBox) — เว็บแพลตฟอร์มเรียน + ลงมือทำ lab จริงในเบราว์เซอร์

เอกสารนี้ครอบคลุม: ติดตั้งครั้งแรก, ใช้งานประจำวัน, วิธีเพิ่มด่านใหม่, และการแก้ปัญหาที่เจอบ่อย

---

## สิ่งที่ต้องมีก่อน (ติดตั้งครั้งเดียว)

| โปรแกรม | หมายเหตุ |
|---|---|
| **Docker Desktop** | เปิดค้างไว้จนขึ้น Engine running |
| **Python 3.10+** | ตอนติดตั้งต้องติ๊ก ✅ *Add Python to PATH* |
| **Node.js 20 LTS** | สำหรับ frontend |
| **Git** | สำหรับ clone / pull |

> ติดตั้งเสร็จแล้ว **ปิด terminal แล้วเปิดใหม่** ทุกครั้ง เพื่อให้มันเห็นคำสั่ง python / node

---

## ส่วนประกอบของระบบ (รู้ไว้จะ debug ง่าย)

| ส่วน | พอร์ต | หน้าที่ |
|---|---|---|
| **Frontend** (Next.js) | 3000 | หน้าเว็บที่ผู้เล่นเห็น |
| **Platform backend** (Flask) | 8001 | จัดการ login, คลังด่าน, บทเรียน |
| **Lab Manager** (Flask) | 8000 | สั่ง Docker สร้าง/ลบ container ของ lab |
| **MySQL + phpMyAdmin** | 3306 / 8080 | ฐานข้อมูล (users, challenges, lessons, solves) |
| **Docker image** `cyber-range-lab:dev` | — | รวมโค้ดทุกด่าน ("อบ" ไว้ตอน build) |

> **แนวคิดสำคัญ:** git ขน *โค้ด* แต่ไม่ขน *ข้อมูลในฐานข้อมูล* — บัญชีผู้ใช้และด่านที่เพิ่มผ่านหน้า Admin อยู่ใน DB ของแต่ละเครื่อง ไม่วิ่งข้ามเครื่องผ่าน git (ดูหัวข้อ "ทำให้ด่านถาวร")

---

## ติดตั้งครั้งแรก

### 1. Clone + สร้างไฟล์ .env
```
git clone <ลิงก์ repo>
cd mktlab-senior-project\backend
copy .env.example .env
```
ค่าใน `.env` ใช้ค่าตั้งต้นได้เลย (backend ตั้ง default ให้ตรงกันแล้ว)

### 2. เปิดฐานข้อมูล (อยู่ในโฟลเดอร์ `backend`)
```
docker compose -f docker-compose.db.yml up -d
```
- ครั้งแรกจะสร้างตารางจาก `database/schema.sql` ให้อัตโนมัติ (รวม users, challenges, lessons, solves + seed ด่านเริ่มต้น 4 ด่าน)
- phpMyAdmin: http://localhost:8080 — user `root` รหัส `change_me_root_pw`

> ⚠️ **ถ้าขึ้น error port 3306 ถูกใช้อยู่** แปลว่ามี MySQL ตัวอื่นเปิดอยู่ ดูหัวข้อ "แก้ปัญหา"

### 3. Build Docker image (ในโฟลเดอร์ `backend`, ใช้เวลา 3–5 นาที)
```
docker build -t cyber-range-lab:dev .
```

### 4. เปิด Lab Manager (terminal ที่ 1 — เปิดค้างไว้)
```
cd backend\lab-manager
python -m pip install -r requirements.txt
python api.py
```
ขึ้น `Running on http://0.0.0.0:8000` = ผ่าน

### 5. เปิด Platform backend (terminal ที่ 2 — เปิดค้างไว้)
```
cd backend\platform-backend
python -m pip install -r requirements.txt
python seed_lessons.py
python seed_challenges.py
python app.py
```
ขึ้น `Running on http://0.0.0.0:8001` = ผ่าน
(`seed_lessons.py` + `seed_challenges.py` รันครั้งเดียวก็พอ)

### 6. เปิด Frontend (terminal ที่ 3)
```
cd frontend
npm install
npm run dev
```
เปิด http://localhost:3000 แล้ว login ด้วย **`testuser` / `test1234`** (บัญชีนี้เป็น admin)

---

## ใช้งานประจำวัน (หลังติดตั้งแล้ว)

เปิด Docker Desktop ให้ขึ้น Engine running ก่อน (ฐานข้อมูลจะเปิดเองพร้อม Docker) แล้วเปิด 3 terminal:
```
cd backend\lab-manager      && python api.py
cd backend\platform-backend && python app.py
cd frontend                 && npm run dev
```
ตัด `pip install` / `npm install` / `seed_*` ออกได้ (ทำไปแล้วตอนติดตั้ง)

---

## วิธีเพิ่มด่านใหม่ (ด่านแบบเว็บ)

### 1. สร้างโครงด้วย script (ในโฟลเดอร์ `backend`)
```
python new_challenge.py --id my-challenge --title "ชื่อด่าน" --category "หมวด" --difficulty 1
```
script จะเลือก port ว่างให้เอง และต่อสายให้อัตโนมัติใน Dockerfile, supervisord, docker_client, catalog

### 2. เขียนช่องโหว่จริง
แก้ไฟล์ `backend\challenges\my-challenge\app.py` (ตอนแรกเป็นโครงเปล่าที่สะท้อนค่ากลับ)

### 3. Rebuild image (ในโฟลเดอร์ `backend`)
```
docker build -t cyber-range-lab:dev .
```
> ⚠️ **ทุกครั้งที่สร้างหรือแก้โค้ดในโฟลเดอร์ `challenges/` ต้อง rebuild เสมอ** เพราะโค้ดด่านถูกอบเข้า image ตอน build

### 4. Restart backend
- Lab Manager: `Ctrl+C` แล้ว `python api.py`
- Platform: `Ctrl+C` แล้ว `python app.py`

### 5. เพิ่มด่านในคลังผ่านหน้า Admin
เข้า **Admin → คลังด่าน → เพิ่มด่านใหม่** กรอก id เดียวกัน แล้วติ๊ก **เปิดให้เล่น**

### 6. ลองเล่น
หน้า Challenges → ด่านใหม่ → เริ่มเล่น

---

## ทำให้ด่านถาวร (ให้ทุกเครื่องได้ด่านเท่ากัน)

ด่านที่เพิ่มผ่านหน้า Admin อยู่แค่ใน DB เครื่องตัวเอง ถ้าอยากให้เป็นด่านถาวรของโปรเจค (เพื่อน/อาจารย์ pull แล้วมีด้วย):

**เครื่องที่เพิ่มด่าน:**
```
cd backend\platform-backend
python export_challenges.py          # ดึงด่านจาก DB -> เขียนลง challenges_seed_data.py
```
แล้ว commit + push ทั้ง:
- `challenges_seed_data.py` (ข้อมูลด่าน)
- โฟลเดอร์ `challenges/<id>/` (โค้ดด่าน)
- ไฟล์ที่ `new_challenge.py` แก้ (Dockerfile, supervisord.conf, docker_client.py, catalog.py)

**เครื่องที่รับไป:**
```
git pull
cd backend\platform-backend && python seed_challenges.py   # ข้อมูล -> DB
cd backend && docker build -t cyber-range-lab:dev .          # โค้ด -> image
```

> **ด่านสมบูรณ์ = ข้อมูล (export→seed) + โค้ด (git→rebuild)** ขาดอย่างใดอย่างหนึ่งด่านจะไม่เล่นได้

---

## แก้ปัญหาที่เจอบ่อย

### Port 3306 ถูกใช้อยู่ (ฐานข้อมูลเปิดไม่ขึ้น)
มี MySQL ตัวอื่นรันอยู่ หาตัวที่จับ port:
```
netstat -ano | findstr :3306
tasklist | findstr <PID ที่ได้>
```
- ถ้าเป็น `mysqld.exe` (MySQL ติดตั้งลง Windows) → Win+R พิมพ์ `services.msc` หา **MySQL80** คลิกขวา **Stop**
- ถ้าเป็น container อื่น → `docker stop <ชื่อ>`

### เล่นด่านแล้วหน้าว่าง / "localhost didn't send any data"
container ใช้ image เก่าที่ยังไม่มีด่านนั้น → **rebuild image** (ข้อ 3 ด้านบน) แล้วเริ่มเล่นใหม่

### Container ดับทันทีหลังสร้าง (เครื่องที่ clone จาก git)
ปัญหา CRLF ของ Windows — ปกติ `.gitattributes` + Dockerfile จัดการให้แล้ว ถ้ายังเจอ ลองลบ container ค้าง `docker container prune -f` แล้ว rebuild

### หน้า Admin / บทเรียน / คลังด่านว่าง (ฐานข้อมูลเดิมที่ทำก่อนมีฟีเจอร์)
รัน migration ใน phpMyAdmin (database `cyber_range` → แท็บ SQL) วางเนื้อหาจาก:
- `database/migrate_admin.sql` (ตาราง lessons + is_admin)
- `database/migrate_challenges.sql` (ตาราง challenges)

แล้วรัน `python seed_lessons.py` + `python seed_challenges.py` และ restart Platform + login ใหม่

### ไม่มีเมนู Admin
Logout แล้ว login ใหม่ด้วย `testuser` / `test1234` (ต้องเป็นบัญชี admin)

---

## ⚠️ ข้อควรระวังก่อน demo / ส่งงานจริง

1. **GitHub repo ต้องเป็น Private** — มีเฉลย/flag ของด่านอยู่ในโค้ด
2. **อย่า push ไฟล์ `.env`** — ถูก `.gitignore` กันไว้แล้ว อย่าแก้
3. **ตั้ง `DEV_MODE = False`** ใน `backend/lab-manager/docker_client.py` ก่อน demo (ตอน dev ฟิกซ์รหัส SSH ไว้ player123 — ไม่ปลอดภัยถ้าใช้จริง)
4. **ถ้าเอาขึ้น server จริง** — ลบ `ports: 3306` ของ MySQL ออก (อย่าเปิด DB สู่เน็ตสาธารณะ), จำกัด/ปิด phpMyAdmin, และปิด lab ทันทีหลัง demo เพราะ cyber range เปิดสาธารณะ = ให้ root shell แก่คนแปลกหน้า
