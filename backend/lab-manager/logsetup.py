"""
logsetup.py — ตั้งค่า logging กลางของ service (console + ไฟล์หมุนเวียน)

ใช้แทน print() เพื่อให้มี timestamp/level และเก็บ log ลงไฟล์ (ตามดูย้อนหลังได้)
ไฟล์ log อยู่ที่ backend/logs/<service>.log หมุนเวียนอัตโนมัติ (ไม่บวมเกิน)

ปรับระดับได้ด้วย env:
  LOG_LEVEL=DEBUG|INFO|WARNING|ERROR   (default INFO)
  LOG_DIR=<path>                       (default backend/logs)
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logging(service_name: str) -> logging.Logger:
    level = os.environ.get("LOG_LEVEL", "INFO").upper()
    default_dir = Path(__file__).resolve().parents[1] / "logs"
    log_dir = Path(os.environ.get("LOG_DIR", default_dir))
    log_dir.mkdir(parents=True, exist_ok=True)

    fmt = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s", "%Y-%m-%d %H:%M:%S"
    )

    root = logging.getLogger()
    root.setLevel(level)

    # กันเพิ่ม handler ซ้ำถ้า setup ถูกเรียกหลายครั้ง
    if not any(getattr(h, "_mktlab", False) for h in root.handlers):
        ch = logging.StreamHandler()
        ch.setFormatter(fmt)
        ch._mktlab = True
        root.addHandler(ch)

        fh = RotatingFileHandler(
            log_dir / f"{service_name}.log",
            maxBytes=1_000_000, backupCount=5, encoding="utf-8",
        )
        fh.setFormatter(fmt)
        fh._mktlab = True
        root.addHandler(fh)

    # ลด noise ของ log การเข้าถึงจาก werkzeug (เอาเฉพาะ warning ขึ้นไป)
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    return logging.getLogger(service_name)
