"""lab_client.py — ฝั่ง Platform ไว้ยิง HTTP ไปสั่ง Lab Manager (พอร์ต 8000) พร้อม X-API-Key
หน้าเว็บไม่คุยกับ Lab Manager ตรงๆ (ไม่งั้น key จะโผล่ในเบราว์เซอร์) — Platform เรียกให้แทน
ทุกฟังก์ชัน: ส่ง request + key → ถ้าพัง raise LabError (app.py จับแล้วตอบหน้าเว็บ 502)
→ ปลายทางคือ lab-manager/api.py
"""

import os
import requests

# ที่อยู่ + กุญแจของ Lab Manager (LAB_API_KEY ต้องตรงกับฝั่ง Lab Manager ไม่งั้นโดน 401)
LAB_API_URL = os.environ.get("LAB_API_URL", "http://localhost:8000")
LAB_API_KEY = os.environ.get("LAB_API_KEY", "dev-secret-key-change-me")

TIMEOUT = 40  # Docker สร้าง container อาจใช้เวลาหลายวินาที


class LabError(Exception):
    """error ชนิดของเราเอง: คุยกับ Lab Manager ไม่สำเร็จ (ให้ app.py จับเฉพาะเรื่องนี้ได้)"""

    pass


def _headers():
    """header ที่แนบทุกครั้ง: กุญแจเข้า Lab Manager + บอกว่าเป็น JSON"""
    return {"X-API-Key": LAB_API_KEY, "Content-Type": "application/json"}


def start_lab(challenge_id: str, user_id, ttl_seconds: int = 3600) -> dict:
    """สั่งสร้างห้องใหม่ POST /labs — คืนข้อมูลห้อง (มี flag ด้วย app.py ต้องตัดทิ้งก่อนส่งหน้าเว็บ)
    → api.py:create_lab
    """
    try:
        res = requests.post(
            f"{LAB_API_URL}/labs",
            headers=_headers(),
            json={
                "challenge_id": challenge_id,
                "user_id": str(user_id),      # ป้ายของ Docker เก็บได้แต่ข้อความ
                "ttl_seconds": ttl_seconds,
            },
            timeout=TIMEOUT,
        )
    except requests.RequestException:
        raise LabError("เชื่อมต่อ Lab Manager ไม่ได้ (เปิด lab-manager/api.py อยู่ไหม?)")

    if res.status_code != 201:   # 201 = สำเร็จ (400 ชื่อด่านผิด, 401 key ผิด, 500 Docker พัง)
        raise LabError(_err_message(res, "สร้าง lab ไม่สำเร็จ"))
    return res.json()


def verify_flag(container_id: str, flag: str) -> bool:
    """ส่ง flag ให้ Lab Manager ตรวจ POST /labs/<id>/verify — คืน True ถ้าถูก
    (Platform ไม่รู้เฉลยเอง เพราะตัด flag ทิ้งไปตอนสร้างห้อง) → api.py:verify_flag
    """
    try:
        res = requests.post(
            f"{LAB_API_URL}/labs/{container_id}/verify",
            headers=_headers(),
            json={"flag": flag},
            timeout=TIMEOUT,
        )
    except requests.RequestException:
        raise LabError("เชื่อมต่อ Lab Manager ไม่ได้")

    if res.status_code != 200:
        raise LabError(_err_message(res, "ตรวจ flag ไม่สำเร็จ"))
    return bool(res.json().get("correct"))


def stop_lab(container_id: str) -> bool:
    """สั่งหยุดและลบห้อง DELETE /labs/<id> — คืน True ถ้าสำเร็จ → api.py:delete_lab"""
    try:
        res = requests.delete(
            f"{LAB_API_URL}/labs/{container_id}",
            headers=_headers(),
            timeout=TIMEOUT,
        )
    except requests.RequestException:
        raise LabError("เชื่อมต่อ Lab Manager ไม่ได้")

    if res.status_code != 200:
        raise LabError(_err_message(res, "หยุด lab ไม่สำเร็จ"))
    return True


def build_image() -> str:
    """สั่ง build image ใหม่ (background) — คืน build_id ไว้ถามสถานะ → api.py:start_build"""
    try:
        res = requests.post(f"{LAB_API_URL}/build", headers=_headers(), timeout=TIMEOUT)
    except requests.RequestException:
        raise LabError("เชื่อมต่อ Lab Manager ไม่ได้ (เปิด lab-manager/api.py อยู่ไหม?)")
    if res.status_code == 409:
        raise LabError("มีงาน build กำลังทำอยู่ — รอให้เสร็จก่อนแล้วลองใหม่")
    if res.status_code != 202:
        raise LabError(_err_message(res, "สั่ง build ไม่สำเร็จ"))
    return res.json().get("build_id", "")


def reload_config() -> None:
    """สั่ง reload รายชื่อด่าน (หลังลบด่าน) — best-effort ไม่ raise"""
    try:
        requests.post(f"{LAB_API_URL}/reload", headers=_headers(), timeout=TIMEOUT)
    except requests.RequestException:
        pass


def build_status(build_id: str) -> dict:
    """ถามสถานะ build — คืน {status, error, log_tail} → api.py:build_status"""
    try:
        res = requests.get(f"{LAB_API_URL}/build/{build_id}", headers=_headers(), timeout=TIMEOUT)
    except requests.RequestException:
        raise LabError("เชื่อมต่อ Lab Manager ไม่ได้")
    if res.status_code != 200:
        raise LabError(_err_message(res, "ดูสถานะ build ไม่สำเร็จ"))
    return res.json()


def _err_message(res, fallback: str) -> str:
    """เอาข้อความ error ที่ Lab Manager ส่งมา (อ่านไม่ได้ใช้ fallback) เพื่อส่งต่อให้หน้าเว็บ"""
    try:
        data = res.json()
        return data.get("error") or data.get("message") or fallback
    except Exception:
        return fallback
