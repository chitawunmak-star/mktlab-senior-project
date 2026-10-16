# Database (MySQL)

ฐานข้อมูลกลางของทั้งโปรเจค — ใช้โดย backend ทั้งฝั่ง Platform และฝั่ง Lab

## ตารางในระบบ

| ตาราง | ใครเขียน | ใครอ่าน | เก็บอะไร |
|---|---|---|---|
| `users` | Platform backend | ทั้งคู่ | บัญชีผู้เรียน (login/register) |
| `lab_access_tokens` | Platform backend | Lab backend | ใบผ่านทางจาก Platform → Lab |
| `challenge_solves` | Lab backend | Platform (Dashboard) | ใครแก้ challenge ไหนสำเร็จ |

## วิธีรัน (ครั้งแรก)

```bash
# 1. ตั้งรหัสผ่าน (ก๊อป .env.example เป็น .env แล้วแก้ค่า)
cp .env.example .env

# 2. รัน MySQL + phpMyAdmin (รันจาก root ของโปรเจค)
docker compose -f docker-compose.db.yml up -d
```

จะได้:
- **MySQL** ที่ `localhost:3306` — backend เชื่อมต่อผ่าน port นี้
- **phpMyAdmin** ที่ http://localhost:8080 — หน้าเว็บดูตารางแบบ GUI
  (login ด้วย user/password ที่ตั้งใน `.env`)

ตอน start ครั้งแรก MySQL จะรัน `schema.sql` อัตโนมัติ สร้างตารางให้ครบเลย

## คำสั่งที่ใช้บ่อย

```bash
# ดู log
docker compose -f docker-compose.db.yml logs -f mysql

# หยุด (ข้อมูลยังอยู่)
docker compose -f docker-compose.db.yml down

# หยุด + ลบข้อมูลทั้งหมด (reset ฐานข้อมูล / ใช้เมื่อแก้ schema.sql)
docker compose -f docker-compose.db.yml down -v
```

> ⚠️ **สำคัญ:** `schema.sql` รันอัตโนมัติ "เฉพาะครั้งแรก" ที่สร้าง volume เท่านั้น
> ถ้าแก้ `schema.sql` ทีหลัง ต้อง `down -v` (ลบ volume) แล้ว `up` ใหม่ ถึงจะรันใหม่

## หมายเหตุด้านความปลอดภัย (ตอนขึ้น server จริง)

- ลบ `ports: - "3306:3306"` ของ mysql ออก แล้วให้ backend อยู่ใน network เดียวกัน
  (`cyber_range_net`) แทน เพื่อไม่ให้ MySQL โผล่ออกเน็ตสาธารณะ
- เปลี่ยนรหัสผ่านใน `.env` เป็นรหัสแข็งแรงจริง
- ปิด/จำกัดการเข้าถึง phpMyAdmin (เครื่องมือ dev ไม่ควรเปิดสู่สาธารณะ)
