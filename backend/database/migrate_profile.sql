-- ==========================================================================
-- Migration: เพิ่ม display_name + avatar ให้ตาราง users เดิม (หน้าตั้งค่าบัญชี)
--
-- รันใน phpMyAdmin (database cyber_range -> แท็บ SQL) วางแล้วกด Go
-- ถ้าขึ้น error "#1060 Duplicate column name" = มีอยู่แล้ว (รันซ้ำได้ ไม่เป็นไร)
-- ==========================================================================
USE cyber_range;

ALTER TABLE users
    ADD COLUMN display_name VARCHAR(100) NOT NULL DEFAULT '';

ALTER TABLE users
    ADD COLUMN avatar MEDIUMTEXT;

-- ตั้ง display_name เริ่มต้น = username ให้ผู้ใช้เดิมที่ยังว่าง
UPDATE users SET display_name = username WHERE display_name = '' OR display_name IS NULL;
