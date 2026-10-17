"""
conftest.py — ตั้งค่าร่วมของ test ทั้งหมด

- เพิ่ม path ของ backend ให้ import โมดูลได้ (platform-backend, lab-manager, backend root)
- ใส่ "fake db" แทน db ตัวจริง เพื่อไม่ให้ตอน import โมดูลไปเปิด connection MySQL จริง
  (db.py ตัวจริงสร้าง connection pool ตั้งแต่ import — จะ error ถ้าไม่มี MySQL)
  test ที่ต้องการข้อมูลจาก DB จะ monkeypatch get_conn เอาเองในแต่ละไฟล์
"""

import sys
import types
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
for sub in ("platform-backend", "lab-manager", "."):
    p = str((BACKEND / sub).resolve())
    if p not in sys.path:
        sys.path.insert(0, p)

# fake db — กัน import db ตัวจริง (ที่จะต่อ MySQL ตอน import)
if "db" not in sys.modules:
    fake = types.ModuleType("db")

    def _unavailable(*args, **kwargs):
        raise RuntimeError("db ตัวจริงไม่พร้อมใน test — ให้ monkeypatch แทน")

    fake.get_conn = _unavailable
    fake.query_one = _unavailable
    fake.execute = _unavailable
    sys.modules["db"] = fake
