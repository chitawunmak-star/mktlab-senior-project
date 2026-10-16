"""
db.py — การเชื่อมต่อ MySQL (ใช้ร่วมกันทุกส่วนของ Platform backend)

ใช้ connection pool เพื่อไม่ต้องเปิด/ปิด connection ใหม่ทุก request
(เร็วกว่า + ไม่เปลือง resource) และดึงค่าเชื่อมต่อจาก environment variable
ไม่ hardcode รหัสผ่านในโค้ด
"""

import os
import mysql.connector
from mysql.connector import pooling

# อ่าน config การเชื่อม DB จาก env (มีค่า default สำหรับ dev)
DB_CONFIG = {
    "host":     os.environ.get("DB_HOST", "localhost"),
    "port":     int(os.environ.get("DB_PORT", "3306")),
    "user":     os.environ.get("DB_USER", "cyber_app"),
    "password": os.environ.get("DB_PASSWORD", "change_me_app_pw"),
    "database": os.environ.get("DB_NAME", "cyber_range"),
}

# สร้าง connection pool ครั้งเดียวตอน import
_pool = pooling.MySQLConnectionPool(
    pool_name="platform_pool",
    pool_size=5,
    **DB_CONFIG,
)


def get_conn():
    """ขอ connection จาก pool (อย่าลืม .close() คืน pool เมื่อใช้เสร็จ)"""
    return _pool.get_connection()


def query_one(sql, params=None):
    """รัน SELECT แล้วคืนแถวเดียว (dict) หรือ None"""
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params or ())
        return cur.fetchone()
    finally:
        conn.close()


def execute(sql, params=None):
    """รัน INSERT/UPDATE/DELETE แล้ว commit, คืน id ของแถวที่เพิ่ง insert"""
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()
