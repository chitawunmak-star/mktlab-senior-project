-- ==========================================================================
-- Migration: เพิ่มระบบ admin + ตาราง lessons ลงใน DB เดิม (ที่มีข้อมูลอยู่แล้ว)
--
-- วิธีใช้: เปิด phpMyAdmin -> เลือก database cyber_range -> แท็บ SQL ->
--          วางทั้งไฟล์นี้ -> Go
-- (ปลอดภัยกับข้อมูลเดิม: ไม่ลบอะไร แค่เพิ่มคอลัมน์/ตาราง)
--
-- เสร็จแล้วรัน seed บทเรียน:  python seed_lessons.py
-- ==========================================================================
USE cyber_range;

-- 1) เพิ่มคอลัมน์ is_admin ให้ตาราง users
--    ถ้าขึ้น error "Duplicate column name 'is_admin'" = มีอยู่แล้ว ข้ามได้เลย
ALTER TABLE users ADD COLUMN is_admin BOOLEAN NOT NULL DEFAULT FALSE;

-- 2) ตั้ง testuser ให้เป็น admin (เปลี่ยนชื่อได้ถ้าอยากให้ใครเป็น admin)
UPDATE users SET is_admin = TRUE WHERE username = 'testuser';

-- 3) สร้างตาราง lessons (ถ้ายังไม่มี)
CREATE TABLE IF NOT EXISTS lessons (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    slug          VARCHAR(50)  NOT NULL UNIQUE,
    title         VARCHAR(255) NOT NULL,
    category      VARCHAR(50)  NOT NULL,
    difficulty    VARCHAR(50),
    what          TEXT,
    why           TEXT,
    how_steps     TEXT,
    payload       TEXT,
    defend        TEXT,
    challenge_id  VARCHAR(50),
    sort_order    INT NOT NULL DEFAULT 0,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- เสร็จแล้ว! ต่อไปรัน  python seed_lessons.py  เพื่อใส่บทเรียน 5 บท
