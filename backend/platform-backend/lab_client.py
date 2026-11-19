"""
lab_client.py — โทรศัพท์ของ Platform (กล่อง ②) ไว้โทรหา Lab Manager (กล่อง ③ พอร์ต 8000)

หลักการ: หน้าเว็บไม่คุยกับ Lab Manager ตรงๆ แต่คุยกับ Platform แล้ว Platform
  ค่อยใช้ไฟล์นี้เรียก Lab Manager ให้ (server คุยกับ server)
  เหตุผล: Lab Manager ต้องใช้ API key ถ้าหน้าเว็บเรียกตรง key จะต้องอยู่ในเบราว์เซอร์
  ใครกด F12 ก็เห็น แบบนี้ key อยู่แค่ฝั่ง server

ทุกฟังก์ชันในไฟล์นี้ใช้ท่าเดียวกัน:
  1) ส่ง HTTP request ไป Lab Manager พร้อม X-API-Key
  2) ต่อไม่ติด หรือได้รหัสตอบกลับที่ไม่ใช่ที่คาดไว้ -> raise LabError (ขว้างลูก error)
  3) สำเร็จ -> คืนผลลัพธ์
  app.py เป็นคนรับลูก LabError ด้วย except แล้วตอบหน้าเว็บว่า 502

ดูสัญญา API ของ Lab Manager ได้ที่ backend/lab-manager/API.md
"""

import os
import requests

# ที่อยู่ + กุญแจของ Lab Manager (อ่านจาก env, มีค่าตั้งต้นสำหรับเครื่อง dev)
#   LAB_API_KEY ต้องตรงกับที่ตั้งไว้ฝั่ง Lab Manager ไม่งั้นโดนตอบ 401
LAB_API_URL = os.environ.get("LAB_API_URL", "http://localhost:8000")
LAB_API_KEY = os.environ.get("LAB_API_KEY", "dev-secret-key-change-me")

# Docker สร้าง container อาจใช้เวลาหลายวินาที -> ตั้ง timeout เผื่อไว้
TIMEOUT = 40


class LabError(Exception):
    """error ชนิดของเราเอง: "คุยกับ Lab Manager ไม่สำเร็จ"

    สร้างเป็นชนิดแยก เพื่อให้ app.py เขียน except lab_client.LabError
    จับเฉพาะปัญหาเรื่อง Lab Manager ได้ (error ชนิดอื่นไม่โดนจับปนไปด้วย)
    """

    pass


def _headers():
    """header ที่แนบไปทุกครั้ง: กุญแจเข้า Lab Manager + บอกว่าข้อมูลเป็น JSON"""
    return {"X-API-Key": LAB_API_KEY, "Content-Type": "application/json"}


def start_lab(challenge_id: str, user_id, ttl_seconds: int = 3600) -> dict:
    """สั่ง Lab Manager สร้างห้องใหม่ -> POST /labs (ไปเจอ create_lab ใน lab-manager/api.py)

    คืนข้อมูลห้องตามที่ Lab Manager ส่งมา (container_id, ports, flag, ssh_user, ssh_password)
    flag อยู่ในนี้ด้วย app.py ต้องเป็นคนตัดทิ้งก่อนส่งให้หน้าเว็บ
    """
    try:
        res = requests.post(
            f"{LAB_API_URL}/labs",
            headers=_headers(),
            json={
                "challenge_id": challenge_id,
                "user_id": str(user_id),      # แปลงเป็นข้อความ เพราะป้ายของ Docker เก็บได้แต่ข้อความ
                "ttl_seconds": ttl_seconds,
            },
            timeout=TIMEOUT,
        )
    except requests.RequestException:
        # ต่อไม่ติดเลย (Lab Manager ปิดอยู่ หรือรอเกิน TIMEOUT วินาที)
        raise LabError("เชื่อมต่อ Lab Manager ไม่ได้ (เปิด lab-manager/api.py อยู่ไหม?)")

    # 201 = สร้างสำเร็จ (ตัวเลขอื่น เช่น 400 ชื่อด่านผิด, 401 key ผิด, 500 Docker พัง)
    if res.status_code != 201:
        raise LabError(_err_message(res, "สร้าง lab ไม่สำเร็จ"))
    return res.json()


def verify_flag(container_id: str, flag: str) -> bool:
    """ส่ง flag ไปให้ Lab Manager ตรวจ -> POST /labs/<id>/verify  คืน True ถ้าถูก

    Platform ไม่รู้เฉลยเอง (ตัด flag ทิ้งไปตั้งแต่ตอนสร้างห้อง) จึงต้องถาม Lab Manager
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
    # bool(...) = แปลงเป็น True/False แน่นอน (ถ้าไม่มีช่อง correct จะได้ False)
    return bool(res.json().get("correct"))


def stop_lab(container_id: str) -> bool:
    """สั่งหยุดและลบห้อง -> DELETE /labs/<id>  คืน True ถ้าสำเร็จ"""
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
    """เอาข้อความ error ที่ Lab Manager ส่งมา ถ้าอ่านไม่ได้ใช้ข้อความสำรอง (fallback)

    ข้อความนี้จะถูกส่งต่อไปถึงหน้าเว็บ ผู้เล่นจะได้เห็นว่าพังเพราะอะไร
    """
    try:
        data = res.json()
        return data.get("error") or data.get("message") or fallback
    except Exception:
        return fallback
