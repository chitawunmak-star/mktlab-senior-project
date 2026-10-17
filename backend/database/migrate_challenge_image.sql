-- ==========================================================================
-- Migration: เพิ่มคอลัมน์ image_url (รูปปกการ์ด) ให้ตาราง challenges เดิม
--
-- ใช้เมื่อฐานข้อมูลถูกสร้างก่อนมีฟีเจอร์รูปปกถาวร
-- รันใน phpMyAdmin (database cyber_range -> แท็บ SQL) วางแล้วกด Go
--
-- ถ้าขึ้น error "#1060 Duplicate column name 'image_url'" = มีคอลัมน์อยู่แล้ว
-- (รันซ้ำได้ ถือว่าไม่เป็นไร)
-- ==========================================================================
USE cyber_range;

ALTER TABLE challenges
    ADD COLUMN image_url VARCHAR(512) NOT NULL DEFAULT '';
