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
    last_login_at TIMESTAMP NULL,

    -- สิทธิ์แอดมิน (TRUE = เข้าหน้า admin จัดการบทเรียน/คลังได้)
    is_admin      BOOLEAN NOT NULL DEFAULT FALSE,

    -- ชื่อที่โชว์ (แก้ได้ในหน้าตั้งค่า) — ต่างจาก username ที่ใช้ login (แก้ไม่ได้)
    display_name  VARCHAR(100) NOT NULL DEFAULT '',
    -- รูปโปรไฟล์ เก็บเป็น data URL ที่ย่อแล้ว (ว่าง = ใช้รูป default)
    avatar        MEDIUMTEXT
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

    -- แต้มที่ได้จริงตอนแก้สำเร็จ = 100 - (10 x จำนวนคำใบ้ที่ขอไปในด่านนี้)
    earned_points INT NOT NULL DEFAULT 0,

    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,

    -- 1 คน แก้ 1 challenge นับได้ครั้งเดียว (กันนับซ้ำถ้าแก้โจทย์เดิมหลายรอบ)
    UNIQUE KEY unique_solve (user_id, challenge_id)
) ENGINE=InnoDB;


-- --------------------------------------------------------------------------
-- hint_usage — จำว่าผู้เล่นแต่ละคนขอคำใบ้ของด่านไหนไปกี่ขั้น
--    ใช้คำนวณแต้มตอนแก้สำเร็จ (ยิ่งขอคำใบ้เยอะ แต้มยิ่งลด)
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS hint_usage (
    user_id       INT NOT NULL,
    challenge_id  VARCHAR(64) NOT NULL,
    hints_used    INT NOT NULL DEFAULT 0,   -- ขอคำใบ้ไปแล้วกี่ขั้น

    PRIMARY KEY (user_id, challenge_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;


-- --------------------------------------------------------------------------
-- 4) lessons — บทเรียนในหน้า Learning Path (แอดมินเพิ่ม/แก้/ลบผ่านหน้า admin ได้)
--    ย้ายจากที่เคย hardcode ใน frontend มาเก็บใน DB เพื่อให้แก้เนื้อหาได้โดยไม่ต้องแก้โค้ด
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS lessons (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    slug          VARCHAR(50)  NOT NULL UNIQUE,   -- ชื่อสั้นไม่ซ้ำ เช่น 'sqli'
    title         VARCHAR(255) NOT NULL,
    category      VARCHAR(50)  NOT NULL,          -- หมวด (frontend เอาไปเลือกสี/ไอคอน)
    difficulty    VARCHAR(50),                    -- ข้อความ เช่น 'ง่าย'

    -- ฟิลด์เก่า (แบบแยกช่อง) — ยังเก็บไว้เพื่อ backward-compat กับบทเรียนเดิม
    what          TEXT,   -- มันคืออะไร (+ เปรียบเทียบ)
    why           TEXT,   -- ทำไมถึงเกิด
    how_steps     TEXT,   -- วิธีทำ (1 ขั้นตอนต่อ 1 บรรทัด)
    payload       TEXT,   -- ตัวอย่าง payload (ไม่มีก็เว้นว่าง)
    defend        TEXT,   -- ป้องกันยังไง

    -- เนื้อหาบทเรียนแบบ Markdown (ตัวหลักใหม่ — แก้ผ่าน editor แบบ blog ในหน้า admin)
    -- ถ้ามี body จะใช้ body แสดงผล; ถ้าว่างค่อย fallback ไปฟิลด์เก่าด้านบน
    body          MEDIUMTEXT,

    challenge_id  VARCHAR(50),        -- ลิงก์ไป lab (เว้นว่าง = บทปูพื้นฐาน)
    sort_order    INT NOT NULL DEFAULT 0,  -- ลำดับการแสดง (น้อยขึ้นก่อน)
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;


-- --------------------------------------------------------------------------
-- ตาราง challenges — คลังด่าน (แคตตาล็อก)
-- ย้ายมาจาก catalog.py เพื่อให้ admin เพิ่ม/แก้/ลบ ด่านได้จากหน้าเว็บ
-- หมายเหตุ: ตั้ง available=TRUE ได้ก็ต่อเมื่อมีโค้ด lab + rebuild image แล้ว
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS challenges (
    id            VARCHAR(64)  PRIMARY KEY,       -- เช่น 'sqli-login' (ตรงกับโฟลเดอร์ lab)
    title         VARCHAR(255) NOT NULL,
    category      VARCHAR(100) NOT NULL,          -- เช่น 'SQL Injection'
    difficulty    INT NOT NULL DEFAULT 1,         -- 1=ง่าย 2=กลาง 3=ยาก
    description   TEXT,
    available     BOOLEAN NOT NULL DEFAULT FALSE, -- เปิดให้เล่นจริงไหม
    sort_order    INT NOT NULL DEFAULT 0,
    image_url     MEDIUMTEXT NULL,                  -- รูปปกการ์ด (data URL base64 ที่ระบบย่อแล้ว) เสิร์ฟผ่าน GET /challenges/<id>/cover
    hints         TEXT,                             -- คำใบ้ 1 บรรทัด/ขั้น (สูงสุด 3) — ขอแล้วลดแต้ม
    mission       TEXT NULL,                        -- การ์ด "วิธีเล่นด่านนี้" JSON {goal,start,flag,tools}
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- seed 4 ด่านตั้งต้น (ตรงกับ catalog.py เดิม)
INSERT INTO challenges (id, title, category, difficulty, description, available, sort_order) VALUES
    ('sqli-login',   'Login Bypass คลาสสิก',     'SQL Injection', 1, 'ฟอร์ม Login ที่ไม่ได้กรอง input — เจาะเข้าระบบโดยไม่ต้องรู้รหัสผ่าน', TRUE, 1),
    ('suid-privesc', 'SUID Privilege Escalation', 'OS / Linux',    2, 'ได้ shell สิทธิ์ต่ำแล้ว ยกระดับเป็น root ผ่าน SUID binary ที่ตั้งค่าพลาด', TRUE, 2),
    ('stored-xss',   'เว็บบอร์ด: Stored XSS',     'XSS',           2, 'ฝัง script ผ่านช่องแสดงความคิดเห็น เพื่อขโมย session ของ admin', TRUE, 3),
    ('idor-files',   'ใบแจ้งหนี้ของคนอื่น',        'IDOR',          1, 'แก้ไข ID ใน URL เพื่อดูใบแจ้งหนี้ของผู้ใช้คนอื่น', TRUE, 4)
ON DUPLICATE KEY UPDATE id = id;


-- --------------------------------------------------------------------------
-- ข้อมูลตัวอย่างสำหรับทดสอบ (seed) — ลบออกได้ตอนใช้งานจริง
-- password_hash ด้านล่างคือ bcrypt ของคำว่า "test1234" (ไว้ทดสอบ login)
-- --------------------------------------------------------------------------
-- password_hash นี้คือ bcrypt ของ "test1234" ที่ถูกต้อง (ตรวจแล้ว)
INSERT INTO users (username, email, password_hash, is_admin) VALUES
    ('testuser', 'test@example.com', '$2b$12$Vj5E5CIJb91AHNsvnV5TDOX3FI/U0DTnRVlv7.kZfQFr6FCTBJs02', TRUE)
ON DUPLICATE KEY UPDATE username = username;

-- ตั้ง testuser เป็น admin (เผื่อ row เดิมมีอยู่แล้ว ON DUPLICATE ด้านบนไม่แตะ is_admin)
UPDATE users SET is_admin = TRUE WHERE username = 'testuser';

-- ตัวอย่างการแก้ challenge สำเร็จของ testuser (ไว้ทดสอบ dashboard ให้มีตัวเลขจริง)
-- แก้ 2 ด่าน: sqli-login (วันนี้), idor-files (เมื่อวาน)
INSERT INTO challenge_solves (user_id, challenge_id, solved_at)
SELECT u.id, 'sqli-login', NOW() FROM users u WHERE u.username = 'testuser'
ON DUPLICATE KEY UPDATE solved_at = solved_at;

INSERT INTO challenge_solves (user_id, challenge_id, solved_at)
SELECT u.id, 'idor-files', NOW() - INTERVAL 1 DAY FROM users u WHERE u.username = 'testuser'
ON DUPLICATE KEY UPDATE solved_at = solved_at;
