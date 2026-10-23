-- ==========================================================================
-- Migration: เพิ่มคอลัมน์ body (Markdown) ให้ตาราง lessons เดิม
--
-- ใช้ตอนต้องการให้หน้า Admin แก้บทเรียนแบบ editor (Markdown + พรีวิว)
-- รันใน phpMyAdmin (database cyber_range -> แท็บ SQL) วางแล้วกด Go
-- ถ้าขึ้น error "#1060 Duplicate column name" = มีอยู่แล้ว (รันซ้ำได้ ไม่เป็นไร)
--
-- หลังรันเสร็จ ให้ไปรัน  python migrate_lessons_to_markdown.py  (ในโฟลเดอร์ platform-backend)
-- เพื่อแปลงบทเรียนเดิม (ช่อง what/why/how/...) ให้กลายเป็น Markdown ใน body อัตโนมัติ
-- ==========================================================================
USE cyber_range;

ALTER TABLE lessons
    ADD COLUMN body MEDIUMTEXT AFTER defend;
