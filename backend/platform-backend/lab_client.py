"""
lab_client.py — ตัวกลางให้ Platform เรียก Lab Manager (:8000)

Frontend จะไม่คุยกับ Lab Manager ตรงๆ แต่คุยกับ Platform แล้ว Platform
ค่อยเรียก Lab Manager ให้ (server-to-server) — วิธีนี้ปลอดภัยกว่าเพราะ
API key ของ Lab Manager อยู่แค่ฝั่ง server ไม่หลุดไปที่ browser

ดูสัญญา API ของ Lab Manager ได้ที่ backend/lab-manager/API.md
"""

import os
import requests

# ที่อยู่ + กุญแจของ Lab Manager (อ่านจาก env, มี default สำหรับ dev)
LAB_API_URL = os.environ.get("LAB_API_URL", "http://localhost:8000")
LAB_API_KEY = os.environ.get("LAB_API_KEY", "dev-secret-key-change-me")

# Docker สร้าง container อาจใช้เวลาหลายวินาที -> ตั้ง timeout เผื่อไว้
TIMEOUT = 40


class LabError(Exception):
    """ข้อผิดพลาดตอนคุยกับ Lab Manager (เอาไว้แปลงเป็น error ให้ frontend)"""

    pass


def _headers():
    return {"X-API-Key": LAB_API_KEY, "Content-Type": "application/json"}


def start_lab(challenge_id: str, user_id, ttl_seconds: int = 3600) -> dict:
    """
    สั่ง Lab Manager สร้าง lab ใหม่
    คืน dict ตามที่ Lab Manager ส่งมา (container_id, name, status, ports,
    flag, ssh_user, ssh_password)
    """
    try:
        res = requests.post(
            f"{LAB_API_URL}/labs",
            headers=_headers(),
            json={
                "challenge_id": challenge_id,
                "user_id": str(user_id),
                "ttl_seconds": ttl_seconds,
            },
            timeout=TIMEOUT,
        )
    except requests.RequestException:
        raise LabError("เชื่อมต่อ Lab Manager ไม่ได้ (เปิด lab-manager/api.py อยู่ไหม?)")

    if res.status_code != 201:
        raise LabError(_err_message(res, "สร้าง lab ไม่สำเร็จ"))
    return res.json()


def verify_flag(container_id: str, flag: str) -> bool:
    """ส่ง flag ไปให้ Lab Manager ตรวจ — คืน True ถ้าถูก"""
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
    """สั่งหยุด + ลบ lab — คืน True ถ้าสำเร็จ"""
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
    """สั่ง Lab Manager build image ใหม่ (background) — คืน build_id ไว้ถามสถานะ"""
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
    """สั่ง Lab Manager reload รายชื่อด่าน (เรียกหลังลบด่าน) — best-effort ไม่ raise"""
    try:
        requests.post(f"{LAB_API_URL}/reload", headers=_headers(), timeout=TIMEOUT)
    except requests.RequestException:
        pass  # Lab Manager ไม่อยู่ก็ไม่เป็นไร การลบไฟล์/DB สำเร็จไปแล้ว


def build_status(build_id: str) -> dict:
    """ถามสถานะ build — คืน {status: building/success/failed, error, log_tail}"""
    try:
        res = requests.get(f"{LAB_API_URL}/build/{build_id}", headers=_headers(), timeout=TIMEOUT)
    except requests.RequestException:
        raise LabError("เชื่อมต่อ Lab Manager ไม่ได้")
    if res.status_code != 200:
        raise LabError(_err_message(res, "ดูสถานะ build ไม่สำเร็จ"))
    return res.json()


def _err_message(res, fallback: str) -> str:
    """ดึงข้อความ error จาก response ของ Lab Manager (ถ้ามี)"""
    try:
        data = res.json()
        return data.get("error") or data.get("message") or fallback
    except Exception:
        return fallback
