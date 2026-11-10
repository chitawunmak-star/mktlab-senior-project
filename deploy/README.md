# อัปเดตเว็บ MKTLAB บนเซิร์ฟเวอร์

เซิร์ฟเวอร์: `46.225.48.195` (Hetzner) · โค้ดอยู่ที่ `/opt/mktlab` · บริการ: `mktlab-web`, `mktlab-platform`, `mktlab-lab`

## แก้ผ่านหน้าเว็บ Admin ได้เลย (ไม่ต้องอัปเดตเซิร์ฟเวอร์)
บทเรียน, รูปในบทเรียน, ชื่อ/คำอธิบาย/คำใบ้ของด่าน, รูปปกการ์ดด่าน, เปิด/ปิดด่าน

## แก้โค้ด (หน้าเว็บ / backend / ด่านใหม่) → อัปเดตตามนี้
1. บีบโฟลเดอร์โปรเจกต์เป็น zip (ไม่ต้องรวม `node_modules` — รวมมาก็ได้ สคริปต์ตัดทิ้งให้)
2. อัปโหลดขึ้นเซิร์ฟเวอร์ (รันบน Windows ที่ prompt `PS C:\...>`):
   ```
   scp mktlab.zip root@46.225.48.195:/root/
   ```
3. SSH เข้าเซิร์ฟเวอร์แล้วรัน:
   ```
   bash /opt/mktlab/deploy/update.sh /root/mktlab.zip
   ```
   จบที่ข้อความ `อัปเดตเสร็จ ✓`

สคริปต์สำรองฐานข้อมูล + โค้ดเดิมไว้ที่ `/root/backups/` ทุกครั้ง, ไม่แตะไฟล์รหัสผ่านบนเซิร์ฟเวอร์,
รัน `database/migrate_*.sql` ไฟล์ใหม่ให้ครั้งเดียว และ build image ด่านใหม่เฉพาะเมื่อโค้ดด่านเปลี่ยน

## ข้อควรรู้
- ไฟล์ `seed_*.sql` / `set_hints.sql` / `backfill_scores.sql` สคริปต์ **ไม่รัน** ให้ (จะทับข้อมูลที่แก้ในเว็บ)
- migration ใหม่ ให้ตั้งชื่อขึ้นต้น `migrate_` และเขียนให้รันซ้ำได้
- ดู log เมื่อมีปัญหา: `journalctl -u mktlab-platform -u mktlab-lab -u mktlab-web -n 40 --no-pager`
- ย้อนกลับฐานข้อมูล: `gunzip -c /root/backups/db-<เวลา>.sql.gz | docker exec -i cyber_range_mysql mysql -uroot -p cyber_range`
