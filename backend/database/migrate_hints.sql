-- ==========================================================================
-- Migration: ระบบคำใบ้ (hint) + คะแนน (score)
--
-- รันใน phpMyAdmin (database cyber_range -> แท็บ SQL) วางทั้งหมดแล้วกด Go
-- ถ้าขึ้น error "#1060 Duplicate column name" หรือ "table already exists"
--   = มีอยู่แล้ว ข้ามได้ (รันซ้ำได้ ไม่เป็นไร)
-- ==========================================================================
USE cyber_range;

-- 1) คำใบ้ของแต่ละด่าน (1 บรรทัด/ขั้น สูงสุด 3)
ALTER TABLE challenges
    ADD COLUMN hints TEXT AFTER image_url;

-- 2) แต้มที่ได้จริงตอนแก้สำเร็จ (100 - 10 x จำนวนคำใบ้)
ALTER TABLE challenge_solves
    ADD COLUMN earned_points INT NOT NULL DEFAULT 0;

-- 3) ตารางจำว่าใครขอคำใบ้ด่านไหนไปกี่ขั้น
CREATE TABLE IF NOT EXISTS hint_usage (
    user_id       INT NOT NULL,
    challenge_id  VARCHAR(64) NOT NULL,
    hints_used    INT NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, challenge_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;
