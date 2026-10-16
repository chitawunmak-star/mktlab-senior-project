# API Contract — MKTLAB (source of truth)

เอกสารกลางที่ **frontend กับ backend ยึดร่วมกัน**
ถ้าจะเปลี่ยนอะไรในนี้ → บอกอีกฝ่ายก่อนเสมอ แล้วแก้ไฟล์นี้ให้ตรง

**อัปเดตล่าสุด:** 2026-10-16

---

## 0. Base URLs (ตอน dev)

| ระบบ | URL | ใครดูแล |
|---|---|---|
| Frontend (Next.js) | http://localhost:3000 | เพื่อน |
| Platform backend (auth, challenge list, token) | http://localhost:8001 | เรา |
| Lab Manager (สร้าง/ลบ lab, ตรวจ flag) | http://localhost:8000 | เรา |

> frontend เรียก **Platform backend (8001)** เป็นหลัก ส่วนการต่อ Lab (8000)
> ให้ Platform เป็นตัวกลางเรียกให้ (frontend ไม่ต้องเรียก 8000 ตรงๆ)

---

## 1. รายการ Challenge มาตรฐาน ⭐ (ทั้ง 2 ฝั่งต้องใช้ id ชุดนี้)

**นี่คือจุดที่ frontend กับ backend ต้องตรงกัน** — ใช้ `id` ตามนี้เป๊ะๆ

| id (ใช้ในโค้ด) | ชื่อแสดงผล | หมวด | ความยาก | สถานะ |
|---|---|---|---|---|
| `sqli-login` | Login Bypass คลาสสิก | SQL Injection | 1 | ✅ พร้อมเล่น |
| `suid-privesc` | SUID Privilege Escalation | OS / Linux | 2 | ✅ พร้อมเล่น |
| `stored-xss` | เว็บบอร์ด: Stored XSS | XSS | 2 | 🚧 ยังไม่ทำ |
| `idor-files` | ใบแจ้งหนี้ของคนอื่น | IDOR | 1 | 🚧 ยังไม่ทำ |

> **หมายเหตุสำคัญ:** ตอนนี้ frontend ใช้ id คนละชุด (`login-bypass`, `blind-sqli`...)
> และ backend ใช้ (`sqli-login`, `suid-privesc`) — **ต้องเลือกใช้ชุดเดียว**
> เสนอให้ยึดชุดในตารางนี้ (ตรงกับที่ backend สร้าง lab ได้จริงแล้ว)
>
> หมวดที่รองรับ: `SQL Injection`, `XSS`, `CSRF`, `IDOR`, `OS / Linux`

---

## 2. Auth API (Platform backend :8001) — พร้อมใช้แล้ว ✅

### POST /auth/register
```jsonc
// request
{ "username": "newbie01", "email": "a@x.com", "password": "secret123" }
// response 201
{ "message": "...", "token": "<JWT>", "user": { "id": 1, "username": "...", "email": "..." } }
```
กติกา: username 3-50 ตัว · password ≥ 8 ตัว · error 400 (input ไม่ผ่าน) / 409 (ซ้ำ)

### POST /auth/login
```jsonc
// request (ใช้ username หรือ email ก็ได้)
{ "username": "newbie01", "password": "secret123" }
// response 200
{ "message": "...", "token": "<JWT>", "user": { ... } }
```
error 401: "username หรือรหัสผ่านไม่ถูกต้อง" (ข้อความเดียวเสมอ)

### GET /auth/me
```
Header: Authorization: Bearer <token>
// response 200
{ "user": { "id": 1, "username": "...", "email": "...", "created_at": "...", "last_login_at": "..." } }
```
ใช้เช็คว่า token ยัง valid · error 401 = ต้อง login ใหม่

> **วิธีใช้ token ฝั่ง frontend:** หลัง login/register สำเร็จ เก็บ `token` ไว้
> (เช่น localStorage) แล้วแนบใน header ทุก request ที่ต้อง login:
> `Authorization: Bearer <token>`

---

## 2.5 Dashboard API (Platform backend :8001) — พร้อมใช้แล้ว ✅

### GET /dashboard  (ต้อง login)
ข้อมูลสรุปทั้งหมดของหน้า dashboard ใน request เดียว (แทน mock ใน frontend)
```
Header: Authorization: Bearer <token>
```
```jsonc
// response 200
{
  "user": { "username": "NEWBIE01" },
  "stats": {
    "solved_count": 2,          // ด่านที่ผ่านทั้งหมด
    "categories_cleared": 2,    // หมวดที่เคลียร์ครบ
    "categories_total": 5,      // หมวดทั้งหมด -> โชว์ "2/5"
    "last_active": "2026-10-16",// วันใช้งานล่าสุด (null ถ้ายังไม่เคยเล่น)
    "streak_days": 2            // เล่นต่อเนื่องกี่วัน
  },
  "recent_challenges": [        // คลังด่าน - แท็บ "ล่าสุด"
    { "id": "sqli-login", "title": "...", "description": "...",
      "category": "SQL Injection", "solved_at": "..." }
  ],
  "saved_challenges": []        // แท็บ "บันทึก" (ยังไม่มีระบบ bookmark - future)
}
```

### GET /challenges  (ไม่ต้อง login)
รายการ challenge ทั้งหมด (เมตาดาต้าจากแคตตาล็อก backend)
```jsonc
// response 200
{ "challenges": [
  { "id": "sqli-login", "title": "...", "category": "SQL Injection",
    "difficulty": 1, "description": "...", "available": true }
] }
```

---

## 3. Challenge API เพิ่มเติม (Platform backend :8001) — 🚧 ยังไม่ทำ (วางแผนไว้)

### GET /challenges
ดึงรายการ challenge ทั้งหมด (แทน mock ใน `lib/challenges.ts`)
```jsonc
// response 200
{ "challenges": [
  { "id": "sqli-login", "title": "Login Bypass คลาสสิก", "category": "SQL Injection",
    "difficulty": 1, "status": "solved", "description": "..." }
] }
```
> `status` คำนวณจาก user ที่ login อยู่ (solved / in-progress / new)

### POST /challenges/:id/start  (ต้อง login)
ขอเริ่มเล่น challenge → Platform สร้าง lab (เรียก Lab Manager ให้) แล้วคืนข้อมูลเข้าเล่น
```jsonc
// response 200
{ "play_token": "<token>", "target": { "ip": "...", "web_port": 8080, "ssh_port": 2222 }, "expires_at": "..." }
```

### POST /challenges/:id/submit-flag  (ต้อง login)
```jsonc
// request
{ "flag": "FLAG{...}" }
// response 200
{ "correct": true, "points": 100 }   // ถ้าถูก → บันทึก solve ให้อัตโนมัติ
```

---

## 4. สิ่งที่แต่ละฝั่งทำตอนนี้

| | Frontend (เพื่อน) | Backend (เรา) |
|---|---|---|
| ✅ เสร็จ | หน้า UI ทุกหน้า (login/register/challenges/dashboard) | auth API, lab manager, DB, isolation |
| 🚧 กำลังทำ/ต่อไป | ต่อฟอร์ม auth เข้า API (ข้อ 2), เปลี่ยน mock → API | challenge API (ข้อ 3), ระบบ lab token |
| ⏳ รอ | challenge API จาก backend | - |

---

## 5. กติกาการเปลี่ยนแปลง (สำคัญ)

1. จะเปลี่ยน request/response ของ endpoint ไหน → **แก้ไฟล์นี้ก่อน + บอกอีกฝ่าย**
2. จะเพิ่ม/เปลี่ยน challenge id → แก้ตาราง (ข้อ 1) + บอกอีกฝ่าย
3. commit ไฟล์นี้ทุกครั้งที่แก้ จะได้มี history ว่าใครเปลี่ยนอะไร
