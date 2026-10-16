# Demo Dashboard

หน้าเว็บ **ตัวอย่าง** ที่เรียก Lab Manager API จริง ใช้เพื่อ:
1. Demo ให้กรรมการเห็นว่าระบบทำงาน end-to-end ได้
2. เป็นตัวอย่างโค้ดให้เพื่อน (ทีม Dashboard) ดูว่าต้องเรียก API ยังไง

> นี่ไม่ใช่ Dashboard ตัวจริง — ตัวจริงเพื่อนจะทำเอง (มี login, user management ฯลฯ)
> หน้านี้โฟกัสแค่ส่วนที่คุยกับ Lab Manager API เท่านั้น

## วิธีใช้

1. รัน Lab Manager API ก่อน (ดู `../lab-manager/API.md`):
   ```bash
   cd ../lab-manager
   python api.py
   ```
2. เปิด `index.html` ด้วย browser (ดับเบิลคลิกไฟล์ได้เลย)
3. กด "ทดสอบการเชื่อมต่อ" — ถ้าขึ้นเขียวแปลว่า API พร้อม
4. กด "Start Lab" → ดู lab ปรากฏในตาราง → กด Stop เพื่อลบ
5. ทดสอบ verify flag ได้ด้วยการวาง container_id + flag

## ความสามารถในหน้านี้

| ปุ่ม | เรียก API |
|---|---|
| ทดสอบการเชื่อมต่อ | `GET /health` |
| Start Lab | `POST /labs` |
| รีเฟรช / โหลดอัตโนมัติ | `GET /labs` |
| Stop | `DELETE /labs/<id>` |
| ตรวจ Flag | `POST /labs/<id>/verify` |

ทุกอย่างอยู่ในไฟล์เดียว (`index.html`) ไม่ต้อง build ไม่ต้องลง dependency
เพื่อนเอา JavaScript ส่วน `api()` ไปดูเป็นต้นแบบการเรียก API ได้เลย
