-- ==========================================================================
-- Cyber Range — Database Schema (MySQL)
--
-- ไฟล์นี้สร้างตารางทั้งหมดที่ backend ของเราต้องใช้
-- MySQL จะรันไฟล์นี้อัตโนมัติตอน container เริ่มครั้งแรก (ดู docker-compose)
--
-- มี 3 ตาราง:
--   1. users            - บัญชีผู้เรียน (login/register) — backend ฝั่งเราจัดการ
--   2. lab_access_tokens - "ใบผ่านทาง" จาก Platform -> Lab (ยืนยันว่าผ่านบทเรียนแล้ว)
--   3. challenge_solves  - บันทึกว่าใครแก้ challenge ไหนสำเร็จ (ให้ Dashboard อ่าน progress)
-- ==========================================================================

-- ใช้ utf8mb4 เพื่อรองรับภาษาไทย/emoji ได้ครบ
CREATE DATABASE IF NOT EXISTS cyber_range
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE cyber_range;


-- --------------------------------------------------------------------------
-- 1) users — บัญชีผู้เรียน
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    email         VARCHAR(255) NOT NULL UNIQUE,

    -- เก็บเป็น "hash" ของรหัสผ่านเท่านั้น ห้ามเก็บรหัสจริง (plaintext) เด็ดขาด
    -- backend จะใช้ bcrypt/argon2 แฮชก่อนบันทึก (เขียน field ยาว 255 รองรับได้ทุก algorithm)
    password_hash VARCHAR(255) NOT NULL,

    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login_at TIMESTAMP NULL
) ENGINE=InnoDB;


-- --------------------------------------------------------------------------
-- 2) lab_access_tokens — ใบผ่านทางจาก Platform มายัง Lab
--    Platform (เมื่อ user ผ่านบทเรียน) INSERT แถวนี้ แล้ว redirect user
--    มาที่ Lab พร้อม token  ->  ฝั่ง Lab เอา token มา query ตารางนี้เพื่อยืนยันตัวตน
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS lab_access_tokens (
    id            INT AUTO_INCREMENT PRIMARY KEY,

    -- token สุ่มยาวๆ เดายาก (backend generate ด้วย secrets/crypto)
    token         VARCHAR(64) NOT NULL UNIQUE,

    user_id       INT NOT NULL,
    challenge_id  VARCHAR(50) NOT NULL,   -- เช่น 'sqli-login', 'suid-privesc'

    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at    TIMESTAMP NOT NULL,     -- token หมดอายุเมื่อไหร่ (เช่น +1 ชม.)
    used_at       TIMESTAMP NULL,         -- NULL = ยังไม่ถูกใช้ (ใช้ครั้งเดียวจบ)

    -- ถ้า user ถูกลบ token ที่เกี่ยวข้องหายตามไปด้วย
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

    -- ค้นหา token เร็วขึ้น (query หลักของฝั่ง Lab)
    INDEX idx_token (token)
) ENGINE=InnoDB;


-- --------------------------------------------------------------------------
-- 3) challenge_solves — บันทึกการแก้ challenge สำเร็จ
--    ฝั่ง Lab INSERT เมื่อ user ส่ง flag ถูก  ->  Dashboard อ่านตารางนี้โชว์ progress
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS challenge_solves (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    user_id       INT NOT NULL,
    challenge_id  VARCHAR(50) NOT NULL,
    solved_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

    -- 1 คน แก้ 1 challenge นับได้ครั้งเดียว (กันนับซ้ำถ้าแก้โจทย์เดิมหลายรอบ)
    UNIQUE KEY unique_solve (user_id, challenge_id)
) ENGINE=InnoDB;


-- --------------------------------------------------------------------------
-- ข้อมูลตัวอย่างสำหรับทดสอบ (seed) — ลบออกได้ตอนใช้งานจริง
-- password_hash ด้านล่างคือ bcrypt ของคำว่า "test1234" (ไว้ทดสอบ login)
-- --------------------------------------------------------------------------
INSERT INTO users (username, email, password_hash) VALUES
    ('testuser', 'test@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewiFUO8uJ.b8K3bC')
ON DUPLICATE KEY UPDATE username = username;

-- ตัวอย่างการแก้ challenge สำเร็จของ testuser (ไว้ทดสอบ dashboard ให้มีตัวเลขจริง)
-- แก้ 2 ด่าน: sqli-login (วันนี้), idor-files (เมื่อวาน)
INSERT INTO challenge_solves (user_id, challenge_id, solved_at)
SELECT u.id, 'sqli-login', NOW() FROM users u WHERE u.username = 'testuser'
ON DUPLICATE KEY UPDATE solved_at = solved_at;

INSERT INTO challenge_solves (user_id, challenge_id, solved_at)
SELECT u.id, 'idor-files', NOW() - INTERVAL 1 DAY FROM users u WHERE u.username = 'testuser'
ON DUPLICATE KEY UPDATE solved_at = solved_at;
