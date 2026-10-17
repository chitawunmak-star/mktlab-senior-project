-- ==========================================================================
-- Migration: เพิ่มตาราง challenges (คลังด่าน) ให้ฐานข้อมูลเดิม
--
-- ใช้เมื่อฐานข้อมูลถูกสร้างไปแล้วก่อนมีฟีเจอร์ admin จัดการคลังด่าน
-- รันใน phpMyAdmin (แท็บ SQL ของ database cyber_range) หรือ:
--   docker exec -i cyber_range_mysql mysql -u root -p<รหัส> cyber_range < migrate_challenges.sql
--
-- ปลอดภัยที่จะรันซ้ำ (IF NOT EXISTS + ON DUPLICATE KEY)
-- ==========================================================================
USE cyber_range;

CREATE TABLE IF NOT EXISTS challenges (
    id            VARCHAR(64)  PRIMARY KEY,
    title         VARCHAR(255) NOT NULL,
    category      VARCHAR(100) NOT NULL,
    difficulty    INT NOT NULL DEFAULT 1,
    description   TEXT,
    available     BOOLEAN NOT NULL DEFAULT FALSE,
    sort_order    INT NOT NULL DEFAULT 0,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

INSERT INTO challenges (id, title, category, difficulty, description, available, sort_order) VALUES
    ('sqli-login',   'Login Bypass คลาสสิก',     'SQL Injection', 1, 'ฟอร์ม Login ที่ไม่ได้กรอง input — เจาะเข้าระบบโดยไม่ต้องรู้รหัสผ่าน', TRUE, 1),
    ('suid-privesc', 'SUID Privilege Escalation', 'OS / Linux',    2, 'ได้ shell สิทธิ์ต่ำแล้ว ยกระดับเป็น root ผ่าน SUID binary ที่ตั้งค่าพลาด', TRUE, 2),
    ('stored-xss',   'เว็บบอร์ด: Stored XSS',     'XSS',           2, 'ฝัง script ผ่านช่องแสดงความคิดเห็น เพื่อขโมย session ของ admin', TRUE, 3),
    ('idor-files',   'ใบแจ้งหนี้ของคนอื่น',        'IDOR',          1, 'แก้ไข ID ใน URL เพื่อดูใบแจ้งหนี้ของผู้ใช้คนอื่น', TRUE, 4)
ON DUPLICATE KEY UPDATE id = id;
