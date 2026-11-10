"""
docker_client.py — ชั้นที่ห่อ (wrap) การคุย Docker Engine API ไว้ในที่เดียว

ทำไมต้องมีไฟล์นี้แยก:
  - เราอยากให้โค้ดส่วนอื่น (API, Flask ฯลฯ) เรียกใช้ง่ายๆ เช่น
      mgr.start_lab("sqli-login", user_id="u123")
    โดยไม่ต้องรู้รายละเอียดยิบย่อยของ Docker ว่าต้องตั้ง flag/ports/limits ยังไง
  - ถ้าวันหน้าอยากเปลี่ยนจาก docker-py ไปเป็นอย่างอื่น ก็แก้แค่ไฟล์นี้ไฟล์เดียว

ความปลอดภัยที่ฝังไว้ตั้งแต่ชั้นนี้ (สำคัญมากสำหรับโปรเจคด้านความปลอดภัย):
  - ทุก container ที่สร้าง จะถูกจำกัด CPU/RAM เสมอ (กัน 1 คนกิน resource หมดเครื่อง)
  - ตั้ง network แยก + ปิด inter-container communication (กันคนเจาะ lab ตัวเอง
    แล้ววิ่งไปโจมตี lab ของคนอื่น หรือ host)
  - สุ่ม flag ใหม่ต่อ instance (กันคนแชร์ flag กัน)
  - ตั้ง label ติดไว้ทุก container เพื่อให้ตามเก็บกวาด (cleanup) ได้ภายหลัง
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
        """สุ่ม flag ไม่ซ้ำกันต่อ instance เพื่อกันการแชร์เฉลย"""
        token = secrets.token_hex(8)
        return f"FLAG{{{challenge_id}_{token}}}"

    def start_lab(self, challenge_id: str, user_id: str, ttl_seconds: int = 3600):
        """
        สร้าง container ใหม่ 1 ตัวสำหรับ user คนหนึ่ง
        คืนค่าข้อมูลที่ฝั่ง Dashboard ต้องใช้ (container id, port, flag)

        ttl_seconds: อายุของ lab (วินาที) default 3600 = 1 ชม.
                     เก็บเป็น expires_at ใน label ให้ตัว cleanup มาเก็บทีหลัง
        """
        # กันสะสม: ลบ lab เก่าของ user คนนี้ก่อน (1 user มี lab ได้ทีละตัว)
        # กันกรณีผู้เล่นกด "เริ่มเล่น" ซ้ำหลายด่าน/หลายรอบ แล้ว container ค้างเต็มเครื่อง
        try:
            freed = self.reap_user_labs(user_id)
            if freed:
                print(f"[cleanup] ลบ lab เก่าของ user {user_id} จำนวน {freed} ตัว ก่อนสร้างใหม่")
        except Exception as e:
            print(f"[cleanup] เตือน: ลบ lab เก่าของ user ไม่สำเร็จ: {e}")

        flag = self._generate_flag(challenge_id)

        # รหัสผ่าน SSH: โหมด dev ใช้รหัสฟิกซ์ (ทดสอบง่าย), โหมดจริงสุ่มต่อ instance
        if DEV_MODE:
            ssh_password = DEV_FIXED_PASSWORD
        else:
            ssh_password = secrets.token_urlsafe(9)

        # เลือก security profile ตามชนิดของ challenge
        profile = CHALLENGE_PROFILES.get(challenge_id, CHALLENGE_PROFILES["default"])
        # ถ้า challenge นี้ "ไม่" ต้องยกระดับสิทธิ์ ค่อยเปิด no-new-privileges (ปลอดภัยกว่า)
        # ถ้าเป็น challenge privesc ต้องปิดไว้ ไม่งั้น SUID จะถูกบล็อก เล่นไม่ได้
        if profile["allow_privesc"]:
            security_opt = None
        else:
            security_opt = ["no-new-privileges:true"]

        # ตั้งชื่อ container ให้สื่อความหมาย + ไม่ซ้ำ ( มี user_id ติดอยู่)
        suffix = secrets.token_hex(3)
        container_name = f"lab_{challenge_id}_{user_id}_{suffix}"

        # ----- สร้าง network แยกต่อ instance (network isolation) -----
        # แต่ละ lab อยู่ใน network ของตัวเอง -> มองไม่เห็น lab ของคนอื่น (กัน Lab-to-Lab)
        #
        # *** สำคัญ: ไม่ใช้ internal=True ***
        #   internal=True ตัดการเชื่อมต่อภายนอก "ทั้งหมด" รวมถึง port mapping
        #   ที่ให้ user เข้าถึง lab ด้วย -> ports จะว่าง เข้า lab ไม่ได้เลย
        #   เราจึงแยก network (กัน Lab-to-Lab ซึ่งเป็นภัยหลัก) แต่ยังคง port เข้าได้
        #
        #   การตัดเน็ตขาออก (Lab-to-Internet) เป็นภัยรอง จัดการทีหลังด้วย
        #   iptables/firewall ที่ระดับ host ได้โดยไม่กระทบ port เข้า
        #   (เขียน scope ข้อนี้ลงเล่มได้: "network egress filtering เป็น future work")
        net_name = f"labnet_{challenge_id}_{user_id}_{suffix}"
        network = self.client.networks.create(
            name=net_name,
            driver="bridge",
            labels={MANAGED_LABEL: MANAGED_VALUE},  # ติด label ไว้ให้ cleanup เก็บได้
        )

        try:
            container = self.client.containers.run(
                image=LAB_IMAGE,
                name=container_name,
                detach=True,  # รันเบื้องหลัง ไม่ block โปรแกรมเรา
                network=net_name,  # ผูกเข้า network แยกของตัวเอง

                # ----- ส่งค่าเฉพาะ instance เข้าไปใน container -----
                environment={
                    "CHALLENGE_FLAG": flag,
                    "SUID_CHALLENGE_PASSWORD": ssh_password,
                    # entrypoint.sh ใช้เปิดช่องโหว่ของด่าน OS เฉพาะ container ของด่านนั้น
                    "CHALLENGE_ID": challenge_id,
                },

                # ----- เปิด port แบบสุ่มบน host -----
                # ให้ Docker เลือก host port ว่างให้เอง (ค่า None = random)
                # แล้วเราค่อยไปอ่านว่าได้ port อะไรจริงหลังสร้างเสร็จ
                #   5000=sqli, 5001=xss, 5002=idor, 22=SSH, 7681=terminal (ttyd)
                ports=_build_port_bindings(),

                # ----- จำกัดทรัพยากร (กัน resource exhaustion) -----
                mem_limit="256m",
                nano_cpus=500_000_000,  # = 0.5 CPU (1 CPU = 1e9 nano)
                pids_limit=100,         # กัน fork bomb

                # ----- hardening เพิ่มเติม -----
                # no-new-privileges: เปิด/ปิดตาม challenge profile ด้านบน
                #   (challenge privesc ต้องปิด ไม่งั้น SUID ถูกบล็อก)
                security_opt=security_opt,

                # ลด Linux capabilities เพื่อกัน Lab-to-Host (container escape)
                #   แนวทาง: drop เฉพาะ capability ที่ "อันตราย/ใช้แหกออกจาก container"
                #   แทนที่จะ drop ALL (ซึ่งทำให้ sshd พังเพราะขาด cap ที่มันต้องใช้
                #   ตอน privilege separation เช่น SETPCAP, SYS_CHROOT)
                #
                #   capability ที่ drop (อันตรายที่สุดสำหรับ cyber range):
                #   - SYS_ADMIN : "เกือบเท่า root" ใช้ mount/จัดการระบบ -> แหก container
                #   - SYS_PTRACE: debug/trace process อื่น -> อ่าน memory, inject
                #   - SYS_MODULE: โหลด kernel module -> คุม kernel ของ host
                #   - NET_ADMIN : จัดการ network ของ host
                #   - DAC_READ_SEARCH: ข้ามการเช็คสิทธิ์อ่านไฟล์ -> อ่านไฟล์ host
                #   ที่เหลือ (รวม SETUID/SETGID/SYS_CHROOT) ยังอยู่ ทำให้ sshd +
                #   SUID challenge ทำงานได้ปกติ
                cap_drop=[
                    "SYS_ADMIN", "SYS_PTRACE", "SYS_MODULE",
                    "NET_ADMIN", "DAC_READ_SEARCH",
                ],

                # ----- label ไว้ตามเก็บกวาดภายหลัง + เก็บ state ติดกับ container -----
                # เก็บ flag และเวลาหมดอายุไว้ใน label เลย ข้อดีคือถ้า API server
                # restart ก็ยังตรวจ flag / รู้เวลาหมดอายุได้ ไม่ต้องมี database แยก
                labels={
                    MANAGED_LABEL: MANAGED_VALUE,
                    "challenge_id": challenge_id,
                    "user_id": user_id,
                    "flag": flag,
                    "expires_at": str(int(time.time()) + ttl_seconds),
                    "network_name": net_name,  # เก็บไว้ลบ network ตอน cleanup
                },

                # ลบ container อัตโนมัติเมื่อมันหยุด (กันขยะค้าง)
                auto_remove=False,  # ตั้ง False ไว้ก่อนเพื่อ debug ได้ ตอน prod ค่อยพิจารณา
            )

            # reload เพื่อดึงข้อมูล port ที่ Docker จัดให้จริง
            # บางเครื่อง (เช่น Docker Desktop บน Windows) port ยังไม่พร้อมทันที
            # -> ลองอ่านซ้ำทุก 0.5 วิ สูงสุด ~10 วิ จนกว่าจะได้ port terminal
            ports = {}
            for _ in range(20):
                container.reload()
                ports = self._extract_ports(container, challenge_id)
                if "term" in ports:
                    break
                time.sleep(0.5)

            return {
                "container_id": container.id[:12],
                "name": container_name,
                "status": container.status,
                "ports": ports,              # เช่น {"web": 49153, "ssh": 49154}
                "flag": flag,                # Dashboard เก็บไว้ validate ตอน user ส่ง flag มา
                "ssh_user": "player",        # ชื่อ user สำหรับ login challenge #2
                "ssh_password": ssh_password,  # รหัสผ่านสุ่มต่อ instance (ใช้ทดสอบ/แสดงให้ผู้เล่น)
                "network": net_name,           # lab นี้อยู่ใน network แยกของตัวเอง (กัน Lab-to-Lab)
            }

        except APIError as e:
            # ถ้าสร้าง container ล้มเหลว ต้องลบ network ที่เพิ่งสร้างไปด้วย
            # ไม่งั้นจะมี network ขยะค้างทุกครั้งที่ start ล้มเหลว
            try:
                network.remove()
            except Exception:
                pass
            # ส่ง error กลับไปให้ชั้น API จัดการต่อ (ไม่ crash ทั้งระบบ)
            raise RuntimeError(f"ไม่สามารถสร้าง lab ได้: {e}") from e

    def _extract_ports(self, container, challenge_id: str) -> dict:
        """
        อ่าน host port ที่ Docker map ให้ แล้วเลือก 'web' ให้ตรงกับ challenge ที่ขอ
        (image เป็น monolithic มีหลายเว็บคนละ port -> ต้องเลือกให้ถูกตัว)
        """
        port_map = container.attrs["NetworkSettings"]["Ports"]

        def host_of(key):
            entry = port_map.get(key)
            return int(entry[0]["HostPort"]) if entry else None

        result = {}
        # web port ของ challenge นี้ (challenge ที่ไม่มีเว็บ เช่น suid -> ไม่ใส่ key web)
        web_internal = CHALLENGE_WEB_PORT.get(challenge_id)
        if web_internal:
            wp = host_of(f"{web_internal}/tcp")
            if wp:
                result["web"] = wp
        ssh = host_of("22/tcp")
        if ssh:
            result["ssh"] = ssh
        term = host_of("7681/tcp")
        if term:
            result["term"] = term
        return result

    def _remove_network(self, net_name: str):
        """ลบ network ตามชื่อ (เงียบๆ ถ้าไม่เจอ หรือยังมีคนใช้อยู่)"""
        if not net_name:
            return
        try:
            self.client.networks.get(net_name).remove()
        except (NotFound, APIError):
            pass

    def stop_lab(self, container_id: str):
        """หยุดและลบ container ของ user + ลบ network ที่คู่กัน"""
        try:
            container = self.client.containers.get(container_id)
            net_name = container.labels.get("network_name")
            container.stop(timeout=5)
            container.remove(force=True)
            # ลบ network หลังลบ container (network ที่ยังมี container ใช้อยู่ ลบไม่ได้)
            self._remove_network(net_name)
            return {"status": "stopped", "container_id": container_id}
        except NotFound:
            # ไม่เจอก็ถือว่าถูกลบไปแล้ว ไม่ต้อง error
            return {"status": "already_gone", "container_id": container_id}

    def list_labs(self):
        """ดู container ของเราทั้งหมดที่กำลังรันอยู่ (ใช้ monitoring/cleanup)"""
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
        """ลบ container + network ของเราทั้งหมด (ใช้ตอน dev หรือ reset ระบบ)"""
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

        # กวาด network ที่อาจค้าง (เช่นจาก start ที่ล้มเหลว) ด้วย label ของเรา
        for net in self.client.networks.list(
            filters={"label": f"{MANAGED_LABEL}={MANAGED_VALUE}"}
        ):
            try:
                net.remove()
            except APIError:
                pass

        return {"removed": removed, "count": len(removed)}

    def verify_flag(self, container_id: str, submitted_flag: str):
        """
        ตรวจว่า flag ที่ user ส่งมา ตรงกับ flag ของ container นั้นไหม
        อ่าน flag จริงจาก label ของ container (ไม่ต้องมี database แยก)

        ใช้ secrets.compare_digest เพื่อเทียบแบบ constant-time
        ป้องกัน timing attack (ความปลอดภัยพื้นฐานของระบบตรวจ flag)
        """
        try:
            container = self.client.containers.get(container_id)
        except NotFound:
            return {"correct": False, "reason": "lab นี้ไม่มีอยู่แล้ว (อาจหมดเวลา)"}

        real_flag = container.labels.get("flag", "")
        is_correct = secrets.compare_digest(
            real_flag.strip(), submitted_flag.strip()
        )
        return {"correct": is_correct}

    def reap_user_labs(self, user_id: str) -> int:
        """
        ลบ lab เก่าทั้งหมดของ user คนหนึ่ง (เรียกก่อนสร้าง lab ใหม่)
        ทำให้ 1 user มี lab ได้ทีละตัว กัน container ค้างสะสมต่อคน
        คืนจำนวน container ที่ลบไป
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
                c.remove(force=True)
                self._remove_network(net_name)
                removed += 1
            except (NotFound, APIError):
                pass
        return removed

    def reap_expired(self):
        """
        เก็บกวาด container ที่ควรลบ:
          1) หมดอายุแล้ว (เลย expires_at) — timeout อัตโนมัติ lab ที่ลืมปิด
          2) crash/หยุดไปแล้ว (status = exited/dead) — เศษที่ค้างจาก container ที่พัง
        ตั้งใจให้ API server เรียกเป็นระยะ (background thread)
        """
        now = int(time.time())
        containers = self.client.containers.list(
            all=True,
            filters={"label": f"{MANAGED_LABEL}={MANAGED_VALUE}"},
        )
        reaped = []
        for c in containers:
            expires_at = c.labels.get("expires_at")
            is_expired = bool(expires_at) and now >= int(expires_at)
            is_dead = c.status in ("exited", "dead")   # container ที่หยุด/พังไปแล้ว
            if is_expired or is_dead:
                try:
                    net_name = c.labels.get("network_name")
                    c.remove(force=True)
                    self._remove_network(net_name)
                    reaped.append(c.name)
                except (NotFound, APIError):
                    pass
        return {"reaped": reaped, "count": len(reaped)}
