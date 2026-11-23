"""
docker_client.py — ไฟล์เดียวในระบบที่สั่ง Docker โดยตรง (กล่อง ③ Lab Manager)

หน้าที่: สร้างห้อง / ตรวจ flag / ลบห้อง / เก็บกวาดห้องที่หมดเวลา
  api.py เป็นคนรับคำสั่งจาก Platform ทาง HTTP แล้วมาเรียกฟังก์ชันในไฟล์นี้อีกที

ทำไมแยกไฟล์นี้ออกมา:
  ไฟล์อื่นเรียกใช้แค่ manager.start_lab("sqli-login", "7") ก็ได้ห้องเลย
  ไม่ต้องรู้รายละเอียดของ Docker ว่าต้องตั้ง flag / พอร์ต / ขีดจำกัดยังไง

แผนที่ไฟล์ (เรียงจากบนลงล่าง):
  ค่าตั้งต้น      LAB_IMAGE, DEV_MODE, CHALLENGE_PROFILES, CHALLENGE_WEB_PORT
  สร้างห้อง      start_lab (ขั้นที่ 1-6) + ฟังก์ชันย่อยที่ขึ้นต้นด้วย _
  ลบห้อง        stop_lab
  ตรวจ flag      verify_flag
  เก็บกวาด       reap_user_labs, reap_expired

ความปลอดภัยที่ใส่ไว้ตอนสร้างห้องทุกห้อง:
  - จำกัด RAM / CPU / จำนวน process (คนเดียวทำเครื่องล่มไม่ได้)
  - network แยกต่อห้อง (เจาะห้องตัวเองได้ ก็ยังมองไม่เห็นห้องคนอื่น)
  - ตัดสิทธิ์อันตรายของ root ทิ้ง (กันแหกออกจากห้องไปถึงเครื่อง host)
  - สุ่ม flag ใหม่ทุกห้อง (เอา flag ไปแจกเพื่อนไม่ได้)
  - แปะป้าย (label) ไว้ทุกห้อง เพื่อจำเจ้าของ / เฉลย / เวลาหมดอายุ และตามเก็บกวาดได้
"""

import os
import sys
import time
import secrets
import docker
from docker.errors import NotFound, APIError


# ชื่อ image ที่เรา build ไว้จาก Dockerfile หลัก (ดู README)
LAB_IMAGE = "cyber-range-lab:dev"

# โฟลเดอร์ backend (build context) = โฟลเดอร์แม่ของ lab-manager/ (ที่มี Dockerfile)
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ==========================================================================
# DEV_MODE: สวิตช์โหมดพัฒนา
#   True  = ฟิกซ์รหัสผ่าน SSH เป็น "player123" ทุก instance (ทดสอบง่าย)
#   False = สุ่มรหัสผ่านใหม่ต่อ instance (ปลอดภัย ใช้ตอน demo/ใช้งานจริง)
#
# *** ก่อน demo จริง: ตั้ง env  LAB_DEV_MODE=false  (ไม่ต้องแก้โค้ด) ***
# เพราะถ้าฟิกซ์รหัสไว้ ผู้เล่นคนหนึ่งจะเดา/แชร์รหัสของ instance คนอื่นได้
# (เขียนเหตุผลนี้ลงเล่มจบได้ในหัวข้อ "ข้อควรระวังด้านความปลอดภัย")
#
# ควบคุมผ่าน env var LAB_DEV_MODE: ค่า "false"/"0"/"no" = ปิด (ปลอดภัย)
# ค่าว่าง/อื่นๆ = เปิด (ค่าเริ่มต้น เพื่อความสะดวกตอน dev)
# ==========================================================================
DEV_MODE = os.environ.get("LAB_DEV_MODE", "true").strip().lower() not in ("false", "0", "no", "off")
DEV_FIXED_PASSWORD = "player123"

# เตือนดังๆ ตอน import ถ้ายังเปิด DEV_MODE อยู่ (กันลืมปิดก่อน demo)
if DEV_MODE:
    print(
        "\n  [!] DEV_MODE เปิดอยู่ — รหัส SSH ถูกฟิกซ์เป็น 'player123' ทุก instance\n"
        "      ก่อน demo/ใช้งานจริง ให้ตั้ง env  LAB_DEV_MODE=false  แล้วรันใหม่\n",
        file=sys.stderr,
    )

# label ที่จะติดทุก container ที่เราสร้าง เพื่อให้ query/cleanup ได้ง่าย
# เช่น "ลบ container ของ cyber-range ทั้งหมด" โดยไม่ไปโดน container อื่นในเครื่อง
MANAGED_LABEL = "managed_by"
MANAGED_VALUE = "cyber-range-lab"

# ==========================================================================
# CHALLENGE PROFILES — ตั้งค่าความปลอดภัยแยกต่อชนิดของ challenge
#
# เหตุผล: challenge แต่ละแบบต้องการ security setting ไม่เหมือนกัน
#   - challenge แบบ web (SQLi, XSS): เปิด no-new-privileges ได้ ปลอดภัยกว่า
#   - challenge แบบ privesc (SUID, sudo): "ต้องปิด" no-new-privileges
#     เพราะทั้งโจทย์คือการยกระดับสิทธิ์ ถ้าเปิดไว้ SUID จะถูกบล็อก เล่นไม่ได้
#
# allow_privesc = True  -> อนุญาตให้ยกระดับสิทธิ์ได้ (ปิด no-new-privileges)
# needs_internet        -> (future work) ตั้งใจไว้ให้ egress filtering ด้วย iptables
#                          ตอนนี้ยังไม่ได้ใช้คุม network เพราะ internal=True จะตัด
#                          port mapping ด้วย ทำให้เข้า lab ไม่ได้ (ดูคอมเมนต์ใน start_lab)
# "default" ใช้กับ challenge ที่ไม่ได้ระบุไว้ (ปลอดภัยไว้ก่อน)
# ==========================================================================
CHALLENGE_PROFILES = {
    # web — ไม่ต้องยกระดับสิทธิ์
    "sqli-login":   {"allow_privesc": False, "needs_internet": False},
    # OS privesc — ต้องยกระดับสิทธิ์ได้
    "suid-privesc": {"allow_privesc": True,  "needs_internet": False},
    # web (Stored XSS) — ไม่ต้องยกระดับสิทธิ์
    "stored-xss":   {"allow_privesc": False, "needs_internet": False},
    # web (IDOR) — ไม่ต้องยกระดับสิทธิ์
    "idor-files":   {"allow_privesc": False, "needs_internet": False},
    "cookie-admin":  {"allow_privesc": False, "needs_internet": False},
    "source-secret":   {"allow_privesc": False, "needs_internet": False},
    "sqli-union":   {"allow_privesc": False, "needs_internet": False},
    "mass-assign":   {"allow_privesc": False, "needs_internet": False},
    # OS (sudo ตั้งค่าพลาด) — sudo ต้องยกระดับสิทธิ์ได้ จึงปิด no-new-privileges
    "sudo-misconfig": {"allow_privesc": True,  "needs_internet": False},
    "debug-leak":   {"allow_privesc": False, "needs_internet": False},
    # NEW_CHALLENGE_PROFILE — new_challenge.py แทรกด่านใหม่เหนือบรรทัดนี้ (อย่าลบ)
    # ค่าเริ่มต้นสำหรับ challenge ที่ยังไม่ระบุ — ปลอดภัยไว้ก่อน
    "default":      {"allow_privesc": False, "needs_internet": False},
}

# ==========================================================================
# CHALLENGE_WEB_PORT — challenge แบบเว็บ ใช้ port ภายใน container อะไร
#   image เป็น monolithic (ทุก challenge รันอยู่ในทุก container) แต่ละเว็บ
#   คนละ port -> ตอนคืนค่าให้เลือก "web port ของ challenge ที่ขอ" ให้ถูกตัว
#   challenge ที่ไม่มีหน้าเว็บ (เช่น suid-privesc) จะไม่อยู่ใน map นี้ -> web = None
# ==========================================================================
CHALLENGE_WEB_PORT = {
    "sqli-login": 5000,
    "stored-xss": 5001,
    "idor-files": 5002,
    "cookie-admin": 5003,
    "source-secret": 5004,
    "sqli-union": 5005,
    "mass-assign": 5006,
    "debug-leak": 5007,
    # NEW_CHALLENGE_WEB_PORT — new_challenge.py แทรกด่านใหม่เหนือบรรทัดนี้ (อย่าลบ)
}


def _build_port_bindings():
    """
    port ที่ต้อง publish ออก host = ทุก web port ของ challenge + SSH(22) + terminal ttyd(7681)
    ดึงจาก CHALLENGE_WEB_PORT อัตโนมัติ -> เพิ่มด่านเว็บใหม่ไม่ต้องมาแก้ตรงนี้
    """
    bindings = {f"{port}/tcp": None for port in CHALLENGE_WEB_PORT.values()}
    bindings["22/tcp"] = None      # SSH (ด่าน OS)
    bindings["7681/tcp"] = None    # ttyd terminal ในเว็บ
    return bindings


class LabManager:
    def __init__(self):
        # from_env() จะอ่าน config การเชื่อม Docker จาก environment ให้อัตโนมัติ
        # (บน Linux ปกติคือต่อผ่าน /var/run/docker.sock)
        self.client = docker.from_env()

    def build_image(self, on_log=None) -> bool:
        """
        Build image หลัก (cyber-range-lab:dev) ใหม่จาก Dockerfile ในโฟลเดอร์ backend
        ใช้ตอน admin เพิ่มด่านใหม่ผ่านเว็บ (อบด่านใหม่เข้า image)

        on_log(str): ถ้าส่งมา จะถูกเรียกทุกบรรทัด log ของ build (เอาไปโชว์หน้าเว็บ)
        คืน True เมื่อสำเร็จ; ถ้า build พังจะ raise RuntimeError พร้อมข้อความ error
        """
        # ใช้ low-level API เพื่อ stream log ทีละบรรทัด (decode=True = ได้เป็น dict)
        stream = self.client.api.build(
            path=BACKEND_DIR,
            dockerfile="Dockerfile",
            tag=LAB_IMAGE,
            rm=True,
            forcerm=True,
            decode=True,
        )
        for chunk in stream:
            if "stream" in chunk:
                line = chunk["stream"].rstrip("\n")
                if line and on_log:
                    on_log(line)
            if "error" in chunk:
                msg = chunk["error"].strip()
                if on_log:
                    on_log("ERROR: " + msg)
                raise RuntimeError(msg)
        return True

    def _generate_flag(self, challenge_id: str) -> str:
        """สุ่ม flag ใหม่ให้ห้องหนึ่งห้อง (ใช้ในขั้นที่ 2 ของ start_lab)

        token_hex(8) = สุ่มเลขฐาน 16 ยาว 16 ตัว เดาไม่ได้
          (ใช้ secrets ไม่ใช้ random เพราะ secrets ออกแบบมาสำหรับงานความปลอดภัย)
        ผลลัพธ์เช่น FLAG{sqli-login_9f3c2a7b1e4d8c06}
          ใน f-string ต้องเขียน {{ และ }} เพื่อให้ได้เครื่องหมาย { } ตัวจริง
        """
        token = secrets.token_hex(8)
        return f"FLAG{{{challenge_id}_{token}}}"

    # ======================================================================
    # สร้างห้องแล็บ (start_lab)
    #
    # หลักการ: ห้องแล็บ 1 ห้อง = container 1 ตัว ที่สร้างจาก image cyber-range-lab:dev
    #   ทุกห้องใช้ image เดียวกันหมด สิ่งที่ทำให้แต่ละห้องต่างกันมี 2 อย่าง
    #     1) ค่าที่ส่งเข้าไปในห้องตอนสร้าง (flag, รหัส SSH, ชื่อด่าน)
    #     2) ป้าย (label) ที่แปะไว้บนตัวห้อง ใช้จำว่าห้องนี้เป็นของใคร เฉลยคืออะไร หมดเวลาเมื่อไหร่
    #
    # ใครเรียก: api.py -> create_lab() ตอน Platform ส่ง POST /labs มา
    #
    # วิธีอ่าน: start_lab เขียนเป็นขั้นที่ 1-6 อ่านจากบนลงล่างได้เลย
    #   รายละเอียดของแต่ละขั้นอยู่ในฟังก์ชันเล็กๆ ข้างล่าง
    #   (ชื่อขึ้นต้นด้วย _ = ฟังก์ชันที่ใช้กันเองภายในไฟล์นี้)
    # ======================================================================
    def start_lab(self, challenge_id: str, user_id: str, ttl_seconds: int = 3600):
        """สร้างห้องแล็บใหม่ 1 ห้องให้ผู้เล่น 1 คน แล้วคืนข้อมูลห้อง (เลขห้อง, พอร์ต, flag)"""

        # ขั้นที่ 1: ลบห้องเก่าของผู้เล่นคนนี้ก่อน
        #   หลักการ: 1 คนมีได้ 1 ห้อง ถ้ากดเริ่มเล่นหลายด่านติดกัน ห้องเก่าจะไม่ค้างกินเครื่อง
        #   หาห้องเก่าได้จากป้าย user_id ที่แปะไว้ตอนสร้าง (ดูขั้นที่ 4)
        self._remove_old_labs_of(user_id)

        # ขั้นที่ 2: เตรียมค่าที่แต่ละห้องไม่ซ้ำกัน
        #   - flag สุ่มใหม่ทุกห้อง: คนที่แก้ได้จะเอา flag ไปแจกเพื่อนไม่ได้ เพราะของเพื่อนเป็นอีกค่า
        #   - suffix สุ่ม 6 ตัว ต่อท้ายชื่อ กันชื่อห้อง/ชื่อ network ชนกัน
        flag = self._generate_flag(challenge_id)
        ssh_password = self._make_ssh_password()
        suffix = secrets.token_hex(3)
        container_name = f"lab_{challenge_id}_{user_id}_{suffix}"
        net_name = f"labnet_{challenge_id}_{user_id}_{suffix}"

        # ขั้นที่ 3: สร้าง network แยกให้ห้องนี้
        #   หลักการ: แต่ละห้องอยู่ใน network ของตัวเอง ถ้าผู้เล่นเจาะห้องตัวเองได้
        #   ก็ยังมองไม่เห็นและโจมตีห้องของคนอื่นไม่ได้
        network = self._create_network(net_name)

        # ขั้นที่ 4-5 อยู่ใน try เพราะ Docker อาจสร้างไม่สำเร็จ
        #   (เช่น ยังไม่ได้ build image, เครื่องทรัพยากรไม่พอ)
        try:
            # ขั้นที่ 4: สร้างห้อง (เหมือนพิมพ์ docker run เอง แต่ใส่การป้องกันเพิ่ม)
            container = self._run_container(
                challenge_id, user_id, container_name, net_name,
                flag, ssh_password, ttl_seconds,
            )
            # ขั้นที่ 5: ถาม Docker ว่าสุ่มได้พอร์ตอะไร (เราไม่ได้กำหนดพอร์ตเอง)
            ports = self._wait_for_ports(container, challenge_id)

        except APIError as e:
            # สร้างไม่สำเร็จ:
            #   - ลบ network ที่เพิ่งสร้างในขั้นที่ 3 ทิ้ง ไม่งั้นจะมี network ขยะค้างทุกครั้งที่พัง
            #   - แปลงเป็น RuntimeError ให้ api.py จับได้ แล้วตอบ Platform ว่า 500 พร้อมข้อความ
            self._remove_network_quietly(network)
            raise RuntimeError(f"ไม่สามารถสร้าง lab ได้: {e}") from e

        # ขั้นที่ 6: ส่งข้อมูลห้องกลับไปให้ api.py -> Platform
        #   flag ถูกส่งไปด้วย แต่ Platform จะไม่ส่งต่อให้หน้าเว็บ (ดู app.py route_start_lab)
        return {
            "container_id": container.id[:12],   # เลขห้อง (12 ตัวแรกของ id เต็ม) หน้าเว็บใช้อ้างถึงห้องนี้
            "name": container_name,
            "status": container.status,
            "ports": ports,                       # เช่น {"web": 49153, "ssh": 49154, "term": 49155}
            "flag": flag,
            "ssh_user": "player",                 # user สิทธิ์ต่ำในห้อง (สร้างไว้ใน Dockerfile)
            "ssh_password": ssh_password,
            "network": net_name,
        }

    # ---------- ฟังก์ชันย่อยของ start_lab (เรียงตามขั้นที่ใช้) ----------

    def _remove_old_labs_of(self, user_id: str):
        """ขั้นที่ 1: ลบห้องเก่าของผู้เล่นคนนี้

        เรียก reap_user_labs() ซึ่งค้นห้องที่มีป้าย user_id ตรงกับคนนี้แล้วลบทิ้ง
        ถ้าลบไม่สำเร็จแค่พิมพ์เตือน ไม่หยุดการสร้างห้องใหม่
        (ผู้เล่นยังเล่นได้ ห้องเก่าที่ค้าง ภารโรง reap_expired จะเก็บให้ตอนหมดเวลา)
        """
        try:
            freed = self.reap_user_labs(user_id)
            if freed:
                print(f"[cleanup] ลบ lab เก่าของ user {user_id} จำนวน {freed} ตัว ก่อนสร้างใหม่")
        except Exception as e:
            print(f"[cleanup] เตือน: ลบ lab เก่าของ user ไม่สำเร็จ: {e}")

    def _make_ssh_password(self) -> str:
        """ขั้นที่ 2: รหัสผ่านของ user player (ใช้ login SSH ในด่าน OS)

        โหมด dev  = player123 ทุกห้อง (ทดสอบง่าย ไม่ต้องดูรหัสทุกครั้ง)
        โหมดจริง = สุ่มใหม่ทุกห้อง (ผู้เล่นเดารหัสห้องคนอื่นไม่ได้)
        สลับโหมดด้วย env LAB_DEV_MODE=false ไม่ต้องแก้โค้ด (ดู DEV_MODE ด้านบนไฟล์)
        """
        if DEV_MODE:
            return DEV_FIXED_PASSWORD
        return secrets.token_urlsafe(9)

    def _create_network(self, net_name: str):
        """ขั้นที่ 3: สร้าง network แยกของห้องนี้

        driver="bridge" = network เสมือนวงเล็กๆ บนเครื่อง มีแค่ห้องนี้อยู่ข้างใน

        ทำไมไม่ใช้ internal=True (ตัดเน็ตทั้งหมด):
          มันจะตัดพอร์ตที่ผู้เล่นใช้เข้าห้องไปด้วย ผู้เล่นจะเข้าห้องไม่ได้เลย
          การตัดเน็ตขาออกจากห้องจึงเป็น future work ทำด้วย firewall ที่เครื่อง host
        """
        return self.client.networks.create(
            name=net_name,
            driver="bridge",
            labels={MANAGED_LABEL: MANAGED_VALUE},   # ติดป้ายไว้ ให้ฟังก์ชันเก็บกวาดหาเจอ
        )

    def _security_options(self, challenge_id: str):
        """ขั้นที่ 4 (ส่วนหนึ่ง): เลือกว่าจะเปิด no-new-privileges ไหม

        no-new-privileges = ห้ามโปรแกรมในห้องได้สิทธิ์เพิ่มขึ้นระหว่างทำงาน
          เช่น รันไฟล์ SUID หรือใช้ sudo แล้วกลายเป็น root ไม่ได้

        ด่านยกระดับสิทธิ์ (suid-privesc, sudo-misconfig) โจทย์คือให้ผู้เล่นกลายเป็น root
          ถ้าเปิดไว้จะเล่นไม่ได้ จึงต้องปิด (ดู allow_privesc ใน CHALLENGE_PROFILES)
        ด่านอื่นทั้งหมดเปิดไว้ (ปลอดภัยกว่า)
        """
        profile = CHALLENGE_PROFILES.get(challenge_id, CHALLENGE_PROFILES["default"])
        if profile["allow_privesc"]:
            return None
        return ["no-new-privileges:true"]

    def _run_container(self, challenge_id, user_id, container_name, net_name,
                       flag, ssh_password, ttl_seconds):
        """ขั้นที่ 4: สร้างห้อง

        containers.run(...) ของ Python = คำสั่ง docker run ที่พิมพ์ใน terminal
        แต่ละบรรทัดข้างล่างเทียบกับตัวเลือกของ docker run ไว้ให้ดู
        """
        # เวลาหมดอายุ = เวลาตอนนี้ (วินาทีนับจากปี 1970) + อายุห้อง (ค่าเริ่มต้น 3600 = 1 ชม.)
        expires_at = int(time.time()) + ttl_seconds

        return self.client.containers.run(
            image=LAB_IMAGE,          # = cyber-range-lab:dev (image ที่รวมทุกด่านไว้)
            name=container_name,      # = --name
            detach=True,              # = -d รันเบื้องหลัง ไม่ต้องรอห้องปิดถึงจะทำงานต่อ
            network=net_name,         # = --network ใส่ห้องเข้า network แยกจากขั้นที่ 3

            # ค่าที่ส่งเข้าไปในห้อง (= -e) จะกลายเป็น environment variable ข้างในห้อง
            #   entrypoint.sh อ่านค่าพวกนี้ตอนห้องเริ่ม:
            #     CHALLENGE_FLAG          -> เขียนลง /root/flag.txt (เว็บด่านก็อ่านค่านี้ไปแสดง)
            #     SUID_CHALLENGE_PASSWORD -> ตั้งเป็นรหัสของ user player
            #     CHALLENGE_ID            -> เปิดช่องโหว่ OS เฉพาะด่านนั้น (กฎ sudo, SUID)
            environment={ #เทียบเท่ากับคำสั่ง docker run -e CHALLENGE_FLAG=FLAG{...}
                "CHALLENGE_FLAG": flag, 
                "SUID_CHALLENGE_PASSWORD": ssh_password,
                "CHALLENGE_ID": challenge_id,
            },

            # เปิดพอร์ต (= -p) แต่ไม่กำหนดเลขเอง
            #   _build_port_bindings() คืนค่าแบบ {"5000/tcp": None, "22/tcp": None, ...}
            #   None = ให้ Docker เลือกพอร์ตว่างบนเครื่องให้เอง
            #   หลักการ: พอร์ตหนึ่งบนเครื่องใช้ได้ทีละห้อง ถ้ากำหนดตายตัว ห้องที่สองจะสร้างไม่ได้
            ports=_build_port_bindings(),

            # จำกัดทรัพยากร: ผู้เล่นคนเดียวทำเครื่องล่มไม่ได้ ห้องอื่นยังเล่นได้ปกติ
            mem_limit="256m",           # RAM ไม่เกิน 256 MB
            nano_cpus=500_000_000,      # CPU ครึ่งคอร์ (1 คอร์ = 1,000,000,000)
            pids_limit=100,             # process ไม่เกิน 100 ตัว กัน fork bomb (โปรแกรมแตกตัวเองจนเครื่องค้าง)

            # ลดสิทธิ์: กันผู้เล่นแหกออกจากห้องไปถึงเครื่อง host
            security_opt=self._security_options(challenge_id),

            # capability = สิทธิ์ย่อยๆ ที่แบ่งมาจากสิทธิ์ root ใน Linux
            #   ตัดทิ้งเฉพาะ 5 ตัวที่ใช้แหกออกจาก container ได้
            #   ไม่ตัดหมด (drop ALL) เพราะ sshd และด่าน SUID ยังต้องใช้บางตัว
            cap_drop=[
                "SYS_ADMIN",        # mount/จัดการระบบ เกือบเท่า root
                "SYS_PTRACE",       # แอบดูและแก้หน่วยความจำของ process อื่น
                "SYS_MODULE",       # โหลดโมดูลเข้า kernel ของเครื่อง host
                "NET_ADMIN",        # แก้การตั้งค่า network
                "DAC_READ_SEARCH",  # อ่านไฟล์โดยข้ามการเช็กสิทธิ์
            ],

            # ป้ายแปะบนห้อง = สมุดจดของ Lab Manager
            #   หลักการ: Lab Manager ไม่มี database ทุกอย่างที่ต้องจำเกี่ยวกับห้อง จดไว้บนห้องเอง
            #   ข้อดี: Lab Manager ดับแล้วเปิดใหม่ ห้องยังอยู่ (Docker ดูแล) ป้ายยังครบ ตรวจ flag ต่อได้ทันที
            labels={
                MANAGED_LABEL: MANAGED_VALUE,    # บอกว่าห้องนี้เป็นของระบบเรา ไม่ใช่ container อื่นในเครื่อง
                "challenge_id": challenge_id,    # ห้องนี้เป็นด่านอะไร (list_labs ใช้แสดง)
                "user_id": user_id,              # ของใคร (ขั้นที่ 1 ใช้หาห้องเก่าของคนนี้)
                "flag": flag,                    # กระดาษเฉลย (verify_flag ใช้ตรวจ) ผู้เล่นในห้องมองไม่เห็นป้าย
                "expires_at": str(expires_at),   # หมดเวลาเมื่อไหร่ (ภารโรง reap_expired ใช้)
                "network_name": net_name,        # network คู่กัน (ใช้ลบ network ตอนลบห้อง)
            },

            # False = ห้องที่หยุดหรือพังยังไม่หายทันที เปิดดู log หาสาเหตุได้
            #   ภารโรง reap_expired จะเก็บห้องสถานะ exited/dead ให้ทีหลัง
            auto_remove=False,
        )

    def _wait_for_ports(self, container, challenge_id: str) -> dict:
        """ขั้นที่ 5: ถาม Docker ว่าห้องนี้ได้พอร์ตอะไร

        หลักการ: Docker เลือกพอร์ตให้หลังห้องเริ่มทำงาน ข้อมูลใน container ที่ถืออยู่
          ยังเป็นของเก่า ต้องเรียก reload() เพื่อดึงข้อมูลล่าสุดจาก Docker
        บางเครื่อง (Docker Desktop บน Windows) ตอบช้า จึงถามซ้ำทุก 0.5 วินาที
          สูงสุด 20 ครั้ง (ประมาณ 10 วินาที) จนกว่าจะได้พอร์ตเทอร์มินัล
        _extract_ports() เลือกเฉพาะพอร์ตที่ผู้เล่นต้องใช้: เว็บของด่านนี้, SSH, เทอร์มินัล
        """
        ports = {}
        for _ in range(20):
            container.reload()
            ports = self._extract_ports(container, challenge_id)
            if "term" in ports:
                break
            time.sleep(0.5)
        return ports

    def _remove_network_quietly(self, network):
        """ลบ network ทิ้ง ถ้าลบไม่ได้ก็ปล่อยไป ไม่ให้ error ซ้อน error (ใช้ตอนสร้างห้องพัง)"""
        try:
            network.remove()
        except Exception:
            pass

    # ======================================================================
    # อ่านพอร์ตของห้อง (ใช้ในขั้นที่ 5 ของ start_lab)
    # ======================================================================
    def _extract_ports(self, container, challenge_id: str) -> dict:
        """เลือกเฉพาะพอร์ตที่ผู้เล่นต้องใช้ จากพอร์ตทั้งหมดที่ Docker สุ่มให้

        หลักการ: ทุกห้องเปิดพอร์ตเว็บของทุกด่าน (5000-5007) + 22 + 7681
          แต่ผู้เล่นต้องการแค่เว็บของด่านที่ตัวเองกดเล่น
          จึงดูจาก CHALLENGE_WEB_PORT ว่าด่านนี้ใช้พอร์ตในห้องเลขอะไร แล้วหยิบเฉพาะตัวนั้น

        ข้อมูลจาก Docker หน้าตาแบบนี้:
          {"5000/tcp": [{"HostPort": "49153"}], "22/tcp": [{"HostPort": "49154"}], ...}
          ซ้าย = พอร์ตในห้อง, HostPort = พอร์ตบนเครื่องที่ Docker สุ่มให้

        คืนค่าแบบ {"web": 49153, "ssh": 49154, "term": 49155}
          ด่านที่ไม่มีหน้าเว็บ (เช่น suid-privesc) จะไม่มี "web"
        """
        port_map = container.attrs["NetworkSettings"]["Ports"]

        # ฟังก์ชันช่วย: ส่งพอร์ตในห้องเข้าไป ได้พอร์ตบนเครื่องกลับมา (ยังไม่ได้พอร์ต = None)
        def host_of(key):
            entry = port_map.get(key)
            return int(entry[0]["HostPort"]) if entry else None

        result = {}
        # พอร์ตเว็บของด่านนี้ (ด่านที่ไม่มีเว็บ .get() จะได้ None แล้วข้ามไป)
        web_internal = CHALLENGE_WEB_PORT.get(challenge_id)
        if web_internal:
            wp = host_of(f"{web_internal}/tcp")
            if wp:
                result["web"] = wp
        ssh = host_of("22/tcp")          # SSH สำหรับด่าน OS
        if ssh:
            result["ssh"] = ssh
        term = host_of("7681/tcp")       # ttyd = เทอร์มินัลบนหน้าเว็บ
        if term:
            result["term"] = term
        return result

    def _remove_network(self, net_name: str):
        """ลบ network ตามชื่อ (ชื่ออ่านมาจากป้าย network_name ของห้อง)

        ถ้าหาไม่เจอ (ลบไปแล้ว) หรือยังมีห้องใช้อยู่ (ลบไม่ได้) ก็ปล่อยไปเงียบๆ
        เพราะเป็นงานเก็บกวาด ไม่ควรทำให้งานหลักพัง
        """
        if not net_name:
            return
        try:
            self.client.networks.get(net_name).remove()
        except (NotFound, APIError):
            pass

    # ======================================================================
    # ลบห้องตอนผู้เล่นกด "หยุด"
    #   ใครเรียก: api.py -> delete_lab() ตอน Platform ส่ง DELETE /labs/<id> มา
    # ======================================================================
    def stop_lab(self, container_id: str):
        """หยุดและลบห้อง แล้วลบ network ที่คู่กัน

        ลำดับสำคัญ: ต้องลบห้องก่อน แล้วค่อยลบ network
          เพราะ network ที่ยังมีห้องต่ออยู่ Docker ไม่ยอมให้ลบ

        ถ้าหาห้องไม่เจอ (หมดเวลาไปแล้ว หรือกดหยุดซ้ำ) ตอบ already_gone ไม่ถือว่า error
          ผลคือกดหยุดกี่ครั้งก็ปลอดภัย

        หมายเหตุ: ฟังก์ชันนี้ไม่ได้เช็กป้าย user_id ว่าห้องเป็นของคนที่สั่งหยุดหรือไม่
          (ข้อจำกัดที่รู้อยู่ ดูเอกสารประกอบ)
        """
        try:
            container = self.client.containers.get(container_id)
            net_name = container.labels.get("network_name")   # อ่านป้ายไว้ก่อน ห้องหายแล้วจะอ่านไม่ได้
            container.stop(timeout=5)       # ขอให้หยุดดีๆ รอได้ 5 วินาที เกินนั้นบังคับหยุด
            container.remove(force=True)    # ลบห้องทิ้ง
            self._remove_network(net_name)  # ลบ network หลังลบห้อง
            return {"status": "stopped", "container_id": container_id}
        except NotFound:
            return {"status": "already_gone", "container_id": container_id}

    # ======================================================================
    # ดูห้องทั้งหมด / ลบห้องทั้งหมด (ใช้ตอนดูแลระบบ)
    # ======================================================================
    def list_labs(self):
        """ดูห้องของระบบเราที่กำลังรันอยู่ทั้งหมด

        หลักการ: ค้นด้วยป้าย managed_by=cyber-range-lab
          จะได้เฉพาะห้องที่ระบบเราสร้าง ไม่ปน container อื่นในเครื่อง (เช่น MySQL)
        """
        containers = self.client.containers.list(
            filters={"label": f"{MANAGED_LABEL}={MANAGED_VALUE}"}
        )
        return [
            {
                "container_id": c.id[:12],
                "name": c.name,
                "status": c.status,
                "challenge_id": c.labels.get("challenge_id"),
                "user_id": c.labels.get("user_id"),
            }
            for c in containers
        ]

    def cleanup_all(self):
        """ลบห้องและ network ของระบบเราทั้งหมด (ใช้ตอน dev หรือ reset ระบบ)

        all=True = รวมห้องที่หยุดไปแล้วด้วย (ปกติ list() เห็นแค่ห้องที่กำลังรัน)
        """
        containers = self.client.containers.list(
            all=True,
            filters={"label": f"{MANAGED_LABEL}={MANAGED_VALUE}"},
        )
        removed = []
        for c in containers:
            net_name = c.labels.get("network_name")
            c.remove(force=True)
            self._remove_network(net_name)
            removed.append(c.name)

        # กวาด network ที่ค้างโดยไม่มีห้อง (เช่น จากการสร้างห้องที่พังกลางทาง)
        for net in self.client.networks.list(
            filters={"label": f"{MANAGED_LABEL}={MANAGED_VALUE}"}
        ):
            try:
                net.remove()
            except APIError:
                pass

        return {"removed": removed, "count": len(removed)}

    # ======================================================================
    # ตรวจ flag ตอนผู้เล่นกด "ส่ง flag"
    #   ใครเรียก: api.py -> verify_flag() ตอน Platform ส่ง POST /labs/<id>/verify มา
    # ======================================================================
    def verify_flag(self, container_id: str, submitted_flag: str):
        """เทียบ flag ที่ผู้เล่นส่งมา กับเฉลยบนป้าย flag ของห้อง

        หลักการ: เฉลยถูกแปะเป็นป้ายตั้งแต่ตอนสร้างห้อง (start_lab ขั้นที่ 4)
          ไม่ได้เก็บใน database และผู้เล่นที่อยู่ในห้องมองไม่เห็นป้าย

        ทำไมใช้ secrets.compare_digest แทน ==
          == จะหยุดเทียบทันทีที่เจอตัวอักษรแรกที่ไม่ตรง
          คนร้ายจับเวลาที่ระบบใช้ตอบ แล้วเดา flag ทีละตัวได้ (เรียกว่า timing attack)
          compare_digest ใช้เวลาเท่ากันเสมอ ไม่ว่าจะผิดตั้งแต่ตัวแรกหรือตัวสุดท้าย

        หมายเหตุ: เทียบกับป้าย flag อย่างเดียว ไม่ได้เทียบป้าย challenge_id / user_id
          (ข้อจำกัดที่รู้อยู่ ดูเอกสารประกอบ)
        """
        # หาห้อง ถ้าไม่เจอแปลว่าหมดเวลาหรือถูกลบไปแล้ว -> ตอบว่าไม่ถูก
        try:
            container = self.client.containers.get(container_id)
        except NotFound:
            return {"correct": False, "reason": "lab นี้ไม่มีอยู่แล้ว (อาจหมดเวลา)"}

        # อ่านเฉลยจากป้าย แล้วเทียบ (.strip() ตัดช่องว่าง/ขึ้นบรรทัดหัวท้ายทิ้ง กันพิมพ์เกินมา)
        real_flag = container.labels.get("flag", "")
        is_correct = secrets.compare_digest(
            real_flag.strip(), submitted_flag.strip()
        )
        return {"correct": is_correct}

    # ======================================================================
    # เก็บกวาด 2 แบบ
    #   reap_user_labs = ลบห้องเก่าของคนหนึ่ง (start_lab ขั้นที่ 1 เรียก)
    #   reap_expired   = ภารโรง ลบห้องหมดเวลา/พัง (api.py เรียกทุก 60 วินาที)
    # ======================================================================
    def reap_user_labs(self, user_id: str) -> int:
        """ลบห้องทั้งหมดของผู้เล่นคนหนึ่ง คืนจำนวนห้องที่ลบไป

        หลักการ: ค้นด้วยป้าย 2 ใบพร้อมกัน คือ managed_by=cyber-range-lab และ user_id=<คนนี้>
          Docker คืนเฉพาะห้องที่มีป้ายครบทั้ง 2 ใบ
        ทำให้ 1 คนมีห้องได้ทีละห้อง ห้องไม่ค้างสะสมจนเครื่องเต็ม
        """
        if not user_id:
            return 0
        containers = self.client.containers.list(
            all=True,
            filters={"label": [f"{MANAGED_LABEL}={MANAGED_VALUE}", f"user_id={user_id}"]},
        )
        removed = 0
        for c in containers:
            try:
                net_name = c.labels.get("network_name")
                c.remove(force=True)              # force=True = ลบได้แม้ห้องยังรันอยู่
                self._remove_network(net_name)
                removed += 1
            except (NotFound, APIError):
                pass                              # ลบห้องไหนไม่ได้ก็ข้ามไปห้องถัดไป
        return removed

    def reap_expired(self):
        """ ลบห้องที่ควรลบ 2 แบบ

          1) หมดเวลาแล้ว: เวลาตอนนี้เลยป้าย expires_at (ผู้เล่นลืมกดหยุด / ปิดเบราว์เซอร์ไปเลย)
          2) พังหรือหยุดไปเอง: สถานะ exited หรือ dead (เช่น entrypoint.sh พังกลางทาง)

        ใครเรียก: thread ภารโรงใน api.py เรียกทุก 60 วินาที
          ห้องจึงหายช่วง 60-61 นาทีหลังสร้าง ไม่ใช่ 60 นาทีพอดี
        """
        now = int(time.time())
        containers = self.client.containers.list(
            all=True,     # ต้องรวมห้องที่หยุดแล้ว ไม่งั้นจะไม่เห็นห้องที่พัง
            filters={"label": f"{MANAGED_LABEL}={MANAGED_VALUE}"},
        )
        reaped = []
        for c in containers:
            expires_at = c.labels.get("expires_at")
            is_expired = bool(expires_at) and now >= int(expires_at)   # เลยเวลาหรือยัง
            is_dead = c.status in ("exited", "dead")                   # หยุด/พังไปแล้วหรือยัง
            if is_expired or is_dead:
                try:
                    net_name = c.labels.get("network_name")
                    c.remove(force=True)
                    self._remove_network(net_name)
                    reaped.append(c.name)
                except (NotFound, APIError):
                    pass
        return {"reaped": reaped, "count": len(reaped)}
