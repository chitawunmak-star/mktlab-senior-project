# Platform Backend

Backend ฝั่ง Platform (Python + Flask) — จัดการ login/register และต่อไปจะมี
บทเรียน, รายการ challenge, การออก token ไปเล่น lab

## วิธีรัน

```bash
cd platform-backend
cp .env.example .env         # แล้วแก้ค่าให้ตรงกับ MySQL
pip install -r requirements.txt
python app.py                # http://localhost:8001
```

> ต้องรัน MySQL ก่อน (ดู ../database/) เพราะ backend ต้องเชื่อมต่อฐานข้อมูล

## API (ให้ frontend เรียก)

ทุก response เป็น JSON · token ส่งใน header `Authorization: Bearer <token>`

### POST /auth/register
สมัครสมาชิก
```json
// body
{ "username": "alice", "email": "alice@x.com", "password": "secret123" }
// ตอบ 201
{ "message": "...", "token": "<JWT>", "user": { "id":1, "username":"alice", "email":"..." } }
```
กติกา: username 3-50 ตัว, email ถูกรูปแบบ, password >= 8 ตัว
error: 400 (input ไม่ผ่าน), 409 (username/email ซ้ำ)

### POST /auth/login
เข้าสู่ระบบ (ใช้ username หรือ email ก็ได้)
```json
// body
{ "username": "alice", "password": "secret123" }
// ตอบ 200
{ "message": "...", "token": "<JWT>", "user": {...} }
```
error: 401 (username หรือรหัสผิด — ข้อความเดียวเพื่อกัน user enumeration)

### GET /auth/me
ดึงข้อมูล user ปัจจุบัน (ต้องแนบ token) — ใช้เช็คว่า token ยัง valid
```
Header: Authorization: Bearer <token>
// ตอบ 200
{ "user": { "id":1, "username":"alice", "email":"...", "created_at":"...", "last_login_at":"..." } }
```
error: 401 (ไม่มี token / token หมดอายุ / ปลอม)

### GET /health
เช็คว่า backend ทำงาน — ตอบ `{ "status": "ok" }`

## ความปลอดภัยที่ใส่ไว้ (เขียนลงเล่มได้)

| เรื่อง | วิธีทำ |
|---|---|
| เก็บรหัสผ่าน | bcrypt hash + salt อัตโนมัติ ไม่เก็บ plaintext |
| จำ session | JWT เซ็นด้วย secret + มีวันหมดอายุ (exp) |
| กัน user enumeration | login ตอบ error เดียวกันไม่ว่า user ไม่มีหรือรหัสผิด |
| validate input | เช็คความยาว/รูปแบบก่อนบันทึก DB |
| ไม่ hardcode secret | DB password + JWT secret อ่านจาก .env |

## โครงสร้างไฟล์

```
platform-backend/
├── app.py            # Flask + routes
├── auth.py           # register/login/JWT + require_auth decorator
├── db.py             # เชื่อม MySQL (connection pool)
├── requirements.txt
└── .env.example
```
