# Lab Manager API — เอกสารสำหรับทีม Dashboard

เอกสารนี้คือ "สัญญา" (contract) ระหว่าง Dashboard (ฝั่งเพื่อน) กับ Lab Manager (ฝั่ง lab)
Dashboard เรียก endpoint พวกนี้ผ่าน HTTP โดยไม่ต้องรู้เรื่อง Docker เลย

## การตั้งค่าเบื้องต้น

- Base URL (ตอน dev): `http://localhost:8000`
- ทุก endpoint (ยกเว้น `/health`) ต้องแนบ header: `X-API-Key: <API key>`
  - ค่า default ตอน dev คือ `dev-secret-key-change-me`
  - เปลี่ยนได้ด้วย environment variable `LAB_API_KEY`

## วิธีรัน API server

```bash
cd lab-manager
pip install -r requirements.txt
python api.py
# API จะรันที่ http://localhost:8000
```

---

## Endpoints

### 1. เช็คสถานะ API
```
GET /health
```
ไม่ต้องใช้ API key — ตอบ `{"status": "ok"}` ถ้า API พร้อม

---

### 2. สร้าง lab ใหม่ให้ user
```
POST /labs
Header: X-API-Key: <key>
Body (JSON):
{
  "challenge_id": "sqli-login",     // ต้องเป็นค่าใน whitelist
  "user_id": "u001",
  "ttl_seconds": 3600               // (optional) อายุ lab วินาที default 3600
}
```
ตอบกลับ (201):
```json
{
  "container_id": "abc123def456",
  "name": "lab_sqli-login_u001_a1b2c3",
  "status": "running",
  "ports": { "web": 50001, "ssh": 50002 },
  "flag": "FLAG{...}",
  "ssh_user": "player",
  "ssh_password": "player123"
}
```
> Dashboard เอา `ports.web` ไปทำลิงก์ให้ user กด เช่น `http://<host>:50001`
> ส่วน `flag` Dashboard จะเก็บไว้เองก็ได้ หรือใช้ endpoint verify (ข้อ 5) ก็ได้

challenge_id ที่รองรับตอนนี้: `sqli-login`, `suid-privesc`

---

### 3. ดู lab ที่รันอยู่ทั้งหมด
```
GET /labs
Header: X-API-Key: <key>
```
ตอบ: `{ "labs": [ {container_id, name, status, challenge_id, user_id}, ... ] }`

---

### 4. หยุด + ลบ lab
```
DELETE /labs/<container_id>
Header: X-API-Key: <key>
```
ตอบ: `{ "status": "stopped", "container_id": "..." }`

---

### 5. ตรวจ flag ที่ user ส่งมา
```
POST /labs/<container_id>/verify
Header: X-API-Key: <key>
Body (JSON): { "flag": "FLAG{...}" }
```
ตอบ: `{ "correct": true }` หรือ `{ "correct": false }`

---

## ตัวอย่างเรียกด้วย curl (ให้เพื่อนลองเทสได้)

```bash
KEY="dev-secret-key-change-me"

# สร้าง lab
curl -X POST http://localhost:8000/labs \
  -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"challenge_id":"sqli-login","user_id":"u001"}'

# ตรวจ flag
curl -X POST http://localhost:8000/labs/<container_id>/verify \
  -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"flag":"FLAG{...}"}'
```

## หมายเหตุด้านความปลอดภัย (เขียนลงเล่มได้)

- timeout อัตโนมัติ: lab ที่ user ลืมปิด จะถูกลบเองเมื่อเลย `ttl_seconds` (reaper ตรวจทุก 60 วิ)
- API key เป็นการกั้นแบบง่าย เหมาะกับการเรียกภายใน (Dashboard <-> Lab Manager)
  ถ้าจะเปิดสู่สาธารณะต้องเพิ่ม auth ที่แข็งแรงกว่า (เช่น JWT, rate limiting)
- challenge_id ถูกตรวจกับ whitelist เสมอ กันการส่งชื่อ image มั่วมาสร้าง container

### Network Isolation (Step 5)

แต่ละ lab ถูกแยกออกจากกันหลายชั้น เพื่อกัน 3 การโจมตี:

| การโจมตี | วิธีกัน | สถานะ |
|---|---|---|
| Lab-to-Lab (เจาะ lab ตัวเองแล้วไปโจมตี lab คนอื่น) | แต่ละ instance อยู่คนละ Docker network | ✅ ทำแล้ว |
| Lab-to-Host (แหกออกจาก container ไปโจมตี host) | `cap_drop=ALL` + เพิ่มกลับเฉพาะที่จำเป็น, no-new-privileges (ต่อ challenge web) | ✅ ทำแล้ว |
| Lab-to-Internet (ใช้ lab เป็นฐานยิงเว็บข้างนอก) | egress filtering ด้วย iptables ที่ระดับ host | ⏳ future work |

> หมายเหตุสำคัญ: ไม่ใช้ Docker `internal=true` เพราะมันตัด port mapping ที่ให้ user
> เข้าถึง lab ด้วย ทำให้เข้า lab ไม่ได้ การกัน Lab-to-Internet จึงเลี่ยงไปทำที่ระดับ
> host (iptables) แทน ซึ่งไม่กระทบ port ขาเข้า — จุดนี้เขียนเป็น future work ในเล่มได้
