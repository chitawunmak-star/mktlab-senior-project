"""docker_client.py — ไฟล์เดียวในระบบที่สั่ง Docker โดยตรง (Lab Manager)
ทำ 4 อย่าง: สร้างห้อง / ตรวจ flag / ลบห้อง / เก็บกวาดห้องหมดเวลา
เรียกจาก: api.py (รับคำสั่งจาก Platform ทาง HTTP แล้วมาเรียกฟังก์ชันในไฟล์นี้)
"""

import os
import sys
import time
import secrets
import docker
from docker.errors import NotFound, APIError


LAB_IMAGE = "cyber-range-lab:dev"  # image ที่ build จาก Dockerfile หลัก
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # build context (มี Dockerfile)

# DEV_MODE: True = ฟิกซ์รหัส SSH เป็น player123 ทุกห้อง (ทดสอบง่าย), False = สุ่มต่อห้อง (ปลอดภัย)
# ก่อน demo จริงตั้ง env LAB_DEV_MODE=false (ไม่ต้องแก้โค้ด)
DEV_MODE = os.environ.get("LAB_DEV_MODE", "true").strip().lower() not in ("false", "0", "no", "off")
DEV_FIXED_PASSWORD = "player123"

if DEV_MODE:
    print(
        "\n  [!] DEV_MODE เปิดอยู่ — รหัส SSH ถูกฟิกซ์เป็น 'player123' ทุก instance\n"
        "      ก่อน demo/ใช้งานจริง ให้ตั้ง env  LAB_DEV_MODE=false  แล้วรันใหม่\n",
        file=sys.stderr,
    )

# ป้ายที่ติดทุก container ของระบบเรา ใช้ค้น/เก็บกวาด โดยไม่ไปโดน container อื่น (เช่น MySQL)
MANAGED_LABEL = "managed_by"
MANAGED_VALUE = "cyber-range-lab"

# ตั้งค่าความปลอดภัยแยกต่อด่าน — allow_privesc=True = ปิด no-new-privileges (ด่านยกระดับสิทธิ์ต้องการ)
CHALLENGE_PROFILES = {
    "sqli-login":   {"allow_privesc": False, "needs_internet": False},
    "suid-privesc": {"allow_privesc": True,  "needs_internet": False},
    "stored-xss":   {"allow_privesc": False, "needs_internet": False},
    "idor-files":   {"allow_privesc": False, "needs_internet": False},
    "cookie-admin":  {"allow_privesc": False, "needs_internet": False},
    "source-secret":   {"allow_privesc": False, "needs_internet": False},
    "sqli-union":   {"allow_privesc": False, "needs_internet": False},
    "mass-assign":   {"allow_privesc": False, "needs_internet": False},
    "sudo-misconfig": {"allow_privesc": True,  "needs_internet": False},
    "debug-leak":   {"allow_privesc": False, "needs_internet": False},
    # NEW_CHALLENGE_PROFILE — new_challenge.py แทรกด่านใหม่เหนือบรรทัดนี้ (อย่าลบ)
    "default":      {"allow_privesc": False, "needs_internet": False},
}

# ด่านเว็บแต่ละด่านใช้ port ภายใน container อะไร (ด่านที่ไม่มีเว็บ เช่น suid-privesc จะไม่อยู่ที่นี่)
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
    """รายการ port ที่ต้อง publish ออก host: ทุก web port + SSH(22) + ttyd(7681) — None = ให้ Docker สุ่มให้"""
    bindings = {f"{port}/tcp": None for port in CHALLENGE_WEB_PORT.values()}
    bindings["22/tcp"] = None
    bindings["7681/tcp"] = None
    return bindings


class LabManager:
    def __init__(self):
        self.client = docker.from_env()  # ต่อ Docker ในเครื่อง (ปกติผ่าน /var/run/docker.sock)

    def build_image(self, on_log=None) -> bool:
        """Build image หลักใหม่จาก Dockerfile (ใช้ตอน admin เพิ่มด่านใหม่)
        on_log(str) ถ้าส่งมา จะถูกเรียกทุกบรรทัด log เพื่อโชว์หน้าเว็บ; พังจะ raise RuntimeError
        → เรียกจาก api.py:start_build
        """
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
        """สุ่ม flag ใหม่ 1 ค่า เช่น FLAG{sqli-login_9f3c...} (ใช้ secrets เพราะเดาไม่ได้)"""
        token = secrets.token_hex(8)
        return f"FLAG{{{challenge_id}_{token}}}"

    def start_lab(self, challenge_id: str, user_id: str, ttl_seconds: int = 3600):
        """สร้างห้องแล็บใหม่ 1 ห้องให้ผู้เล่น 1 คน คืนข้อมูลห้อง (เลขห้อง, พอร์ต, flag)
        ทำเป็น 6 ขั้น: ลบห้องเก่า → สุ่มค่า → สร้าง network → สร้าง container → ถามพอร์ต → คืนข้อมูล
        → เรียกจาก api.py:create_lab
        """
        # ขั้นที่ 1: ลบห้องเก่าของคนนี้ (1 คนมีได้ 1 ห้อง)
        self._remove_old_labs_of(user_id)

        # ขั้นที่ 2: เตรียมค่าที่แต่ละห้องไม่ซ้ำกัน (suffix กันชื่อห้อง/network ชน)
        flag = self._generate_flag(challenge_id)
        ssh_password = self._make_ssh_password()
        suffix = secrets.token_hex(3)
        container_name = f"lab_{challenge_id}_{user_id}_{suffix}"
        net_name = f"labnet_{challenge_id}_{user_id}_{suffix}"

        # ขั้นที่ 3: สร้าง network แยกของห้องนี้ (ห้องมองไม่เห็นกัน)
        network = self._create_network(net_name)

        try:
            # ขั้นที่ 4: สร้างห้อง   ขั้นที่ 5: ถามพอร์ตที่ Docker สุ่มให้
            container = self._run_container(
                challenge_id, user_id, container_name, net_name,
                flag, ssh_password, ttl_seconds,
            )
            ports = self._wait_for_ports(container, challenge_id)

        except APIError as e:
            # พัง: ลบ network ที่เพิ่งสร้างทิ้ง (ไม่ให้ค้าง) แล้วโยน RuntimeError → api.py ตอบ 500
            self._remove_network_quietly(network)
            raise RuntimeError(f"ไม่สามารถสร้าง lab ได้: {e}") from e

        # ขั้นที่ 6: คืนข้อมูลห้อง (flag ถูกส่งด้วย แต่ Platform จะตัดทิ้งก่อนส่งหน้าเว็บ — ดู app.py:route_start_lab)
        return {
            "container_id": container.id[:12],
            "name": container_name,
            "status": container.status,
            "ports": ports,
            "flag": flag,
            "ssh_user": "player",
            "ssh_password": ssh_password,
            "network": net_name,
        }

    # ---------- ฟังก์ชันย่อยของ start_lab ----------

    def _remove_old_labs_of(self, user_id: str):
        """ขั้นที่ 1: ลบห้องเก่าของผู้เล่นคนนี้ (ลบไม่ได้ก็ไม่หยุดการสร้างห้องใหม่)"""
        try:
            freed = self.reap_user_labs(user_id)
            if freed:
                print(f"[cleanup] ลบ lab เก่าของ user {user_id} จำนวน {freed} ตัว ก่อนสร้างใหม่")
        except Exception as e:
            print(f"[cleanup] เตือน: ลบ lab เก่าของ user ไม่สำเร็จ: {e}")

    def _make_ssh_password(self) -> str:
        """ขั้นที่ 2: รหัสผ่าน user player — dev=player123 ทุกห้อง, จริง=สุ่มต่อห้อง (ดู DEV_MODE)"""
        if DEV_MODE:
            return DEV_FIXED_PASSWORD
        return secrets.token_urlsafe(9)

    def _create_network(self, net_name: str):
        """ขั้นที่ 3: สร้าง network แยกของห้องนี้
        ไม่ใช้ internal=True เพราะจะตัดพอร์ตที่ผู้เล่นใช้เข้าห้องไปด้วย (ตัดเน็ตขาออกเป็น future work)
        """
        return self.client.networks.create(
            name=net_name,
            driver="bridge",
            labels={MANAGED_LABEL: MANAGED_VALUE},
        )

    def _security_options(self, challenge_id: str):
        """ขั้นที่ 4 (ส่วนหนึ่ง): เปิด no-new-privileges ไหม
        ด่านยกระดับสิทธิ์ (allow_privesc=True) ต้องปิด (return None) ไม่งั้นเล่นไม่ได้; ด่านอื่นเปิด
        """
        profile = CHALLENGE_PROFILES.get(challenge_id, CHALLENGE_PROFILES["default"])
        if profile["allow_privesc"]:
            return None
        return ["no-new-privileges:true"]

    def _run_container(self, challenge_id, user_id, container_name, net_name,
                       flag, ssh_password, ttl_seconds):
        """ขั้นที่ 4: สร้างห้อง (= docker run พร้อมใส่การป้องกัน)"""
        expires_at = int(time.time()) + ttl_seconds  # เวลาหมดอายุ (วินาที)

        return self.client.containers.run(
            image=LAB_IMAGE,
            name=container_name,
            detach=True,
            network=net_name,

            # ส่งค่าเข้าห้อง (entrypoint.sh อ่านไปใช้): flag → /root/flag.txt + เว็บด่าน, รหัส SSH, ชื่อด่าน
            environment={
                "CHALLENGE_FLAG": flag,
                "SUID_CHALLENGE_PASSWORD": ssh_password,
                "CHALLENGE_ID": challenge_id,
            },

            # เปิดพอร์ต None = ให้ Docker สุ่มพอร์ตว่างบนเครื่องให้ แต่ละห้องจึงได้คนละพอร์ต ไม่ชนกัน
            ports=_build_port_bindings(),

            # จำกัดทรัพยากร: คนเดียวทำเครื่องล่มไม่ได้
            mem_limit="256m",
            nano_cpus=500_000_000,      # CPU ครึ่งคอร์
            pids_limit=100,             # กัน fork bomb

            security_opt=self._security_options(challenge_id),

            # ตัดสิทธิ์ root 5 ตัวที่ใช้แหกออกจาก container (ไม่ตัดหมดเพราะ sshd/ด่าน SUID ยังต้องใช้บางตัว)
            cap_drop=[
                "SYS_ADMIN",
                "SYS_PTRACE",
                "SYS_MODULE",
                "NET_ADMIN",
                "DAC_READ_SEARCH",
            ],

            # ป้าย = สมุดจดของ Lab Manager (ไม่มี database): เจ้าของ / เฉลย / เวลาหมดอายุ / network คู่กัน
            labels={
                MANAGED_LABEL: MANAGED_VALUE,
                "challenge_id": challenge_id,
                "user_id": user_id,
                "flag": flag,                    # เฉลย (verify_flag ใช้) ผู้เล่นในห้องมองไม่เห็น
                "expires_at": str(expires_at),   # ภารโรง reap_expired ใช้
                "network_name": net_name,
            },

            auto_remove=False,  # ห้องพังยังไม่หายทันที เปิดดู log ได้ (ภารโรงเก็บทีหลัง)
        )

    def _wait_for_ports(self, container, challenge_id: str) -> dict:
        """ขั้นที่ 5: ถาม Docker ว่าห้องนี้ได้พอร์ตอะไร
        reload() ดึงข้อมูลล่าสุด; ถามซ้ำทุก 0.5 วิ สูงสุด 20 ครั้ง เพราะ Docker อาจผูกพอร์ตไม่เสร็จทันที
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
        """ลบ network ทิ้งแบบเงียบ (ใช้ตอนสร้างห้องพัง ไม่ให้ error ซ้อน error)"""
        try:
            network.remove()
        except Exception:
            pass

    def _extract_ports(self, container, challenge_id: str) -> dict:
        """หยิบเฉพาะพอร์ตที่ผู้เล่นต้องใช้ (เว็บของด่านนี้, SSH, ttyd) จากพอร์ตทั้งหมดที่ Docker สุ่มให้
        คืนค่าเช่น {"web": 49153, "ssh": 49154, "term": 49155}
        """
        port_map = container.attrs["NetworkSettings"]["Ports"]

        def host_of(key):
            entry = port_map.get(key)
            return int(entry[0]["HostPort"]) if entry else None

        result = {}
        web_internal = CHALLENGE_WEB_PORT.get(challenge_id)   # ด่านที่ไม่มีเว็บ จะได้ None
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
        """ลบ network ตามชื่อ (หาไม่เจอหรือยังมีห้องใช้อยู่ก็ปล่อยเงียบ)"""
        if not net_name:
            return
        try:
            self.client.networks.get(net_name).remove()
        except (NotFound, APIError):
            pass

    def stop_lab(self, container_id: str):
        """หยุดและลบห้อง แล้วลบ network คู่กัน — ต้องลบ container ก่อน (Docker ไม่ให้ลบ network ที่ยังมีห้องต่ออยู่)
        หาห้องไม่เจอ (หมดเวลา/กดซ้ำ) ตอบ already_gone ไม่ถือว่า error
        หมายเหตุ: ไม่เช็กว่าห้องเป็นของคนที่สั่งหยุด (ข้อจำกัดที่รู้อยู่)
        → เรียกจาก api.py:delete_lab
        """
        try:
            container = self.client.containers.get(container_id)
            net_name = container.labels.get("network_name")   # อ่านป้ายก่อน ห้องหายแล้วจะอ่านไม่ได้
            container.stop(timeout=5)
            container.remove(force=True)
            self._remove_network(net_name)
            return {"status": "stopped", "container_id": container_id}
        except NotFound:
            return {"status": "already_gone", "container_id": container_id}

    def list_labs(self):
        """ดูห้องของระบบเราที่กำลังรันอยู่ (ค้นด้วยป้าย managed_by ไม่ปน container อื่น)"""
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
        """ลบห้องและ network ของระบบเราทั้งหมด (ใช้ตอน dev/reset) — all=True รวมห้องที่หยุดแล้ว"""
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

        for net in self.client.networks.list(
            filters={"label": f"{MANAGED_LABEL}={MANAGED_VALUE}"}
        ):
            try:
                net.remove()
            except APIError:
                pass

        return {"removed": removed, "count": len(removed)}

    def verify_flag(self, container_id: str, submitted_flag: str):
        """เทียบ flag ที่ผู้เล่นส่งมา กับเฉลยบนป้าย flag ของห้อง
        ใช้ compare_digest (ไม่ใช้ ==) เพื่อกัน timing attack — ใช้เวลาเท่ากันเสมอไม่ว่าผิดตัวไหน
        หมายเหตุ: เทียบป้าย flag อย่างเดียว ไม่เทียบ challenge_id/user_id (ข้อจำกัดที่รู้อยู่)
        → เรียกจาก api.py:verify_flag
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
        """ลบห้องทั้งหมดของผู้เล่นคนหนึ่ง คืนจำนวนที่ลบ (ค้นด้วยป้าย managed_by + user_id)
        ทำให้ 1 คนมีห้องได้ทีละห้อง → เรียกจาก start_lab (ขั้นที่ 1)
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
        """ภารโรง: ลบห้องที่ (1) หมดเวลา (เลยป้าย expires_at) หรือ (2) พัง/หยุด (สถานะ exited/dead)
        all=True เพื่อให้เห็นห้องที่หยุดด้วย → เรียกจาก api.py:_reaper_loop (ทุก 60 วิ)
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
            is_dead = c.status in ("exited", "dead")
            if is_expired or is_dead:
                try:
                    net_name = c.labels.get("network_name")
                    c.remove(force=True)
                    self._remove_network(net_name)
                    reaped.append(c.name)
                except (NotFound, APIError):
                    pass
        return {"reaped": reaped, "count": len(reaped)}
