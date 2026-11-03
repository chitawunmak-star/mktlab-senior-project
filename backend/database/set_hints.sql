-- ============================================================
-- set_hints.sql — ใส่คำใบ้ 3 ขั้นให้ทุกด่าน (1 บรรทัด = 1 ขั้น, ขอแล้วเสีย 10 แต้ม/ขั้น)
-- รันไฟล์นี้ "หลัง" migrate_hints.sql แล้ว (ต้องมีคอลัมน์ challenges.hints ก่อน)
-- วางทั้งก้อนใน phpMyAdmin > SQL > Go  (รันซ้ำได้ ไม่พัง)
-- ============================================================
USE cyber_range;

-- ด่านไหนไม่มี row ในตาราง UPDATE จะไม่ไปแตะ (0 rows) ไม่ error
-- หมายเหตุ: เครื่องหมาย ' ในคำใบ้เขียนเป็น '' (สองตัว) ตามกฎ SQL

-- 1) sqli-login — SQL Injection login bypass
UPDATE challenges SET hints =
'ระบบเอาค่าที่พิมพ์ไปต่อเป็นคำสั่ง SQL ตรง ๆ โดยไม่กรอง ลองใส่เครื่องหมาย '' (single quote) ในช่อง username ดูว่า query พังไหม
เป้าหมายคือทำให้เงื่อนไขเป็นจริงเสมอ หรือใช้คอมเมนต์ของ SQL ( -- ) ตัดส่วนที่เช็ค password ทิ้ง
ช่อง Username พิมพ์   admin'' --    (เว้นวรรค 1 เคาะหลัง -- ด้วย) แล้วช่อง Password ปล่อยว่าง กด Login จะเข้าเป็น admin'
WHERE id = 'sqli-login';

-- 2) suid-privesc — SUID / PATH hijacking
UPDATE challenges SET hints =
'หา binary ที่ตั้ง SUID bit (รันด้วยสิทธิ์ root) ในเครื่องด้วยคำสั่ง   find / -perm -4000 2>/dev/null
โปรแกรม /usr/local/bin/sysinfo เรียกคำสั่ง ls แบบไม่ใส่ path เต็ม เลยโดน hijack ผ่านตัวแปร $PATH ได้ — สร้าง ls ปลอมไว้หน้า PATH
ทำ ls ปลอมในโฟลเดอร์ว่าง (เนื้อในสั่ง /bin/bash -p), chmod +x, ตั้ง export PATH=โฟลเดอร์นั้น:$PATH แล้วรัน /usr/local/bin/sysinfo จะได้ root shell -> cat /root/flag.txt'
WHERE id = 'suid-privesc';

-- 3) stored-xss — Stored XSS ขโมย cookie
UPDATE challenges SET hints =
'ช่องคอมเมนต์เอาข้อความไป render กลับโดยไม่ sanitize (ฝัง HTML/JS ได้) และมี admin bot แวะมาดูบอร์ดทุก ~8 วิ พร้อม cookie ลับที่มี flag
โพสต์คอมเมนต์ที่เป็น <script> อ่าน document.cookie แล้วส่งค่าออกไปที่ endpoint /steal?c=... จากนั้นรอ bot มาโดน
ใส่คอมเมนต์:   <script>new Image().src=''/steal?c=''+document.cookie</script>   รอสักครู่แล้วดูที่กล่อง STOLEN ด้านล่าง flag จะอยู่ในค่า cookie'
WHERE id = 'stored-xss';

-- 4) idor-files — IDOR เปลี่ยนเลข id
UPDATE challenges SET hints =
'หน้านี้โชว์ใบแจ้งหนี้ตามเลข id ใน URL และระบบไม่เช็กว่าใบนั้นเป็นของคุณจริงไหม ลองเปลี่ยนเลข id ดู
ใบของคุณคือ id 1004 ลองไล่เลขให้ต่ำลง โดยเฉพาะใบของ admin
เปิด URL โดยใส่   ?id=1   (ดูใบของ admin) จะเห็นโน้ตลับที่มี flag อยู่'
WHERE id = 'idor-files';

-- 5) cookie-admin — แก้ cookie role
UPDATE challenges SET hints =
'เว็บจำสิทธิ์ของคุณไว้ใน cookie ชื่อ role ซึ่งฝั่ง client แก้เองได้ (เปิด DevTools > Application > Cookies)
ตอนนี้ role=guest เลยเข้า /panel ไม่ได้ ลองแก้ค่า cookie เป็น admin
ตั้ง cookie   role=admin   แล้ว refresh หน้า /panel จะเห็น flag'
WHERE id = 'cookie-admin';

-- 6) source-secret — ข้อมูลลับในซอร์ส/ไฟล์สำรอง
UPDATE challenges SET hints =
'ข้อมูลลับมักถูกลืมทิ้งไว้ในซอร์สของหน้าเว็บ หรือไฟล์มาตรฐาน ลองกด View Source (Ctrl+U) แล้วดู /robots.txt
ในหน้ามีคอมเมนต์ HTML บอกที่อยู่ไฟล์สำรอง และ robots.txt ก็ Disallow path นั้นไว้ (เท่ากับชี้โพรงเอง)
เปิด URL   /backup.txt   ตรง ๆ flag จะอยู่ในบรรทัด recovery_key'
WHERE id = 'source-secret';
