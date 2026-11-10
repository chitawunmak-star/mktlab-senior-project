-- ==========================================================================
-- Migration: การ์ด "วิธีเล่นด่านนี้" (mission) บนหน้า lab
--
-- เพิ่มคอลัมน์ challenges.mission เก็บ JSON {goal, start, flag, tools}
--   goal  = เป้าหมายของด่าน      start = ควรเริ่มดูตรงไหน
--   flag  = flag อยู่ที่ไหน        tools = ใช้เครื่องมืออะไร
-- แอดมินแก้ได้ในหน้า Admin > คลังด่าน > แก้ไข
--
-- รันซ้ำได้: ADD COLUMN ซ้ำจะ error "Duplicate column" (ไม่เป็นไร)
-- และใส่ภารกิจเริ่มต้นให้ 6 ด่าน เฉพาะด่านที่ยังว่างอยู่ (ไม่ทับที่ admin แก้แล้ว)
-- ==========================================================================
USE cyber_range;

ALTER TABLE challenges ADD COLUMN mission TEXT NULL AFTER hints;

UPDATE challenges SET mission = '{"goal": "เข้าสู่ระบบในชื่อผู้ใช้ admin ให้ได้ โดยที่ไม่รู้รหัสผ่าน", "start": "ฟอร์ม Login ของเว็บในกรอบด้านล่าง ลองกรอกค่าแปลก ๆ แล้วสังเกตว่าเว็บตอบกลับมายังไง", "flag": "ขึ้นในข้อความต้อนรับ หลังล็อกอินเป็น admin สำเร็จ", "tools": "เบราว์เซอร์อย่างเดียวพอ"}'
WHERE id = 'sqli-login' AND (mission IS NULL OR mission = '');
UPDATE challenges SET mission = '{"goal": "เข้าหน้า /panel ซึ่งเปิดให้เฉพาะผู้ดูแลระบบ (admin) เท่านั้น", "start": "เปิดหน้า /panel ดูว่าเว็บบอกว่าคุณเป็นใคร แล้วหาว่าเว็บจำสิทธิ์ของคุณไว้ที่ไหน", "flag": "แสดงในหน้า /panel เมื่อเว็บเชื่อว่าคุณเป็น admin", "tools": "เบราว์เซอร์ + DevTools (กด F12) — แนะนำกด เปิดแท็บใหม่ จะใช้ DevTools ได้สะดวกกว่า"}'
WHERE id = 'cookie-admin' AND (mission IS NULL OR mission = '');
UPDATE challenges SET mission = '{"goal": "แอบดูใบแจ้งหนี้ของผู้ใช้คนอื่น โดยเฉพาะของ admin ที่มีโน้ตลับซ่อนอยู่", "start": "หน้าใบแจ้งหนี้ของคุณเอง — สังเกต URL ของหน้านี้ให้ดี", "flag": "อยู่ในโน้ตลับบนใบแจ้งหนี้ของ admin", "tools": "เบราว์เซอร์ — กด เปิดแท็บใหม่ เพื่อแก้ URL ได้เอง"}'
WHERE id = 'idor-files' AND (mission IS NULL OR mission = '');
UPDATE challenges SET mission = '{"goal": "หาข้อมูลลับที่ผู้พัฒนาเผลอทิ้งไว้บนเว็บนี้", "start": "หน้าแรกของเว็บ — สิ่งที่เห็นบนจอไม่ใช่ทั้งหมดของหน้าเว็บ", "flag": "อยู่ในไฟล์ไฟล์หนึ่งบนเว็บนี้ที่ไม่ควรถูกเปิดเผย", "tools": "เบราว์เซอร์ — กด เปิดแท็บใหม่ แล้วใช้ View Source (Ctrl+U) ได้"}'
WHERE id = 'source-secret' AND (mission IS NULL OR mission = '');
UPDATE challenges SET mission = '{"goal": "ขโมย cookie ของ admin ที่แวะเข้ามาอ่านเว็บบอร์ดเป็นระยะ", "start": "ช่องโพสต์คอมเมนต์ของเว็บบอร์ด — ลองดูว่าข้อความที่โพสต์ถูกแสดงกลับมายังไง", "flag": "อยู่ในค่า cookie ของ admin (admin แวะมาอ่านบอร์ดทุก ~8 วินาที) เว็บมีกล่องแสดงข้อมูลที่ขโมยได้ไว้ให้ด้านล่าง", "tools": "เบราว์เซอร์ + ความรู้ HTML/JavaScript เบื้องต้น"}'
WHERE id = 'stored-xss' AND (mission IS NULL OR mission = '');
UPDATE challenges SET mission = '{"goal": "ยกระดับสิทธิ์จากผู้ใช้ธรรมดา (player) ให้กลายเป็น root", "start": "Terminal ด้านล่าง (ตอนนี้คุณคือ player) — สำรวจว่ามีโปรแกรมไหนรันด้วยสิทธิ์สูงกว่าคุณบ้าง", "flag": "อยู่ในไฟล์ /root/flag.txt ซึ่งอ่านได้เฉพาะ root", "tools": "คำสั่ง Linux พื้นฐาน (ls, cat, find, id) หรือ SSH จากเครื่องตัวเองตามข้อมูลใต้ Terminal"}'
WHERE id = 'suid-privesc' AND (mission IS NULL OR mission = '');
