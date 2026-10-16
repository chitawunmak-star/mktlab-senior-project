"""
cli_test.py — เครื่องมือทดสอบ LabManager จาก command line

ใช้สำหรับทดสอบว่า docker_client.py สั่ง Docker ได้จริง ก่อนจะไปต่อ API
(ต้องมี Docker รันอยู่บนเครื่อง และ build image cyber-range-lab:dev ไว้ก่อน)

วิธีใช้:
    python cli_test.py start sqli-login u001   # สร้าง lab ให้ user u001
    python cli_test.py list                    # ดู lab ที่รันอยู่ทั้งหมด
    python cli_test.py stop <container_id>      # หยุด lab ตาม id
    python cli_test.py cleanup                  # ลบ lab ทั้งหมด (reset)
"""

import sys
import json
from docker_client import LabManager


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return

    mgr = LabManager()
    command = sys.argv[1]

    if command == "start":
        challenge_id = sys.argv[2] if len(sys.argv) > 2 else "sqli-login"
        user_id = sys.argv[3] if len(sys.argv) > 3 else "test-user"
        result = mgr.start_lab(challenge_id, user_id)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        if result.get("ports", {}).get("web"):
            print(f"\n👉 เปิดเบราว์เซอร์: http://localhost:{result['ports']['web']}")
        if result.get("ports", {}).get("ssh"):
            ssh_port = result["ports"]["ssh"]
            # ใช้ 127.0.0.1 แทน localhost เพื่อเลี่ยงปัญหา IPv6 บน Windows
            print(f"👉 SSH: ssh {result['ssh_user']}@127.0.0.1 -p {ssh_port}")
            print(f"   รหัสผ่าน SSH (สุ่มต่อ instance): {result['ssh_password']}")

    elif command == "list":
        labs = mgr.list_labs()
        print(json.dumps(labs, indent=2, ensure_ascii=False))
        print(f"\nรวม {len(labs)} container ที่กำลังรัน")

    elif command == "stop":
        if len(sys.argv) < 3:
            print("ต้องระบุ container_id: python cli_test.py stop <id>")
            return
        result = mgr.stop_lab(sys.argv[2])
        print(json.dumps(result, indent=2, ensure_ascii=False))

    elif command == "cleanup":
        result = mgr.cleanup_all()
        print(json.dumps(result, indent=2, ensure_ascii=False))

    else:
        print(f"ไม่รู้จักคำสั่ง: {command}")
        print(__doc__)


if __name__ == "__main__":
    main()
