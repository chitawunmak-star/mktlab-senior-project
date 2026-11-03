# ระบบ Hint + คะแนน — วิธีติดตั้ง (ทำ 2 ขั้น)

ด่านละ 3 คำใบ้ กดปุ่มเล็กๆ ขอทีละขั้น **ขอ 1 ขั้น = เสีย 10 แต้ม**
ด่านเริ่มต้น 100 แต้ม → ถ้าขอครบ 3 ขั้นเหลือ 70 แต้มตอนแก้ผ่าน
(ไม่ติดลบ ถ้าไม่ขอเลยได้เต็ม 100) คะแนนรวมโชว์ที่ Dashboard

---

## ขั้นที่ 1 — อัปเดตฐานข้อมูล (phpMyAdmin)

เปิด phpMyAdmin → แท็บ **SQL** → วางคำสั่งข้างล่างนี้ → กด Go
(ไฟล์เดียวกันอยู่ที่ `backend/database/migrate_hints.sql` จะเปิดจากไฟล์ก็ได้)

```sql
USE cyber_range;

ALTER TABLE challenges        ADD COLUMN hints TEXT AFTER image_url;
ALTER TABLE challenge_solves  ADD COLUMN earned_points INT NOT NULL DEFAULT 0;

CREATE TABLE IF NOT EXISTS hint_usage (
    user_id      INT NOT NULL,
    challenge_id VARCHAR(64) NOT NULL,
    hints_used   INT NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, challenge_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;
```

> ถ้าขึ้น error **#1060 Duplicate column** แปลว่าเคยรันคอลัมน์นั้นไปแล้ว
> ลบบรรทัด ALTER ที่ซ้ำออก แล้วรันเฉพาะส่วนที่ยังไม่มี

---

## ขั้นที่ 2 — รีสตาร์ท Platform backend

โค้ดฝั่ง backend มีของใหม่ (ไฟล์ `hints.py` + route ใหม่) ต้องรีสตาร์ท
หยุด Platform backend (พอร์ต 8001) แล้วสั่งรันใหม่ตามปกติ

ฝั่ง frontend ไม่ต้องลงแพ็กเกจเพิ่ม (ใช้ไอคอนจาก lucide-react ที่มีอยู่แล้ว)
แค่รัน dev server ต่อได้เลย

---

## ใส่คำใบ้ให้ด่าน

ไปที่หน้า **admin → แก้ด่าน** (หรือตอนอัปโหลดด่านใหม่)
จะมีช่อง **"คำใบ้"** — พิมพ์ **1 บรรทัด = 1 ขั้น** สูงสุด 3 บรรทัด เช่น

```
ลองดูที่ช่อง login ว่ากรองอักขระพิเศษไหม
พิมพ์ ' OR '1'='1 ในช่อง username
flag อยู่หลังจาก login ผ่านแล้ว
```

ด่านไหนไม่ใส่คำใบ้ → ปุ่มขอคำใบ้จะไม่โผล่ (ได้ 100 เต็มเหมือนเดิม)
