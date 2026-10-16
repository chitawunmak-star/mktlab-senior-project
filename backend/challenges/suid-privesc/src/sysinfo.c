/*
 * Challenge: SUID-Privesc (ความยาก: Easy-Medium)
 * ช่องโหว่: SUID binary เรียกคำสั่งภายนอกแบบไม่ระบุ full path (relative name)
 *           ทำให้ผู้โจมตี hijack ผ่านตัวแปร $PATH ได้ และรันโค้ดด้วยสิทธิ์ root
 *
 * สถานการณ์ (เรื่องราวที่จะให้ผู้เรียนอ่าน):
 *   "ผู้ดูแลระบบเขียนเครื่องมือช่วยตรวจสอบระบบชื่อ /usr/local/bin/sysinfo ไว้
 *    แล้วตั้ง SUID bit เป็น root เพื่อให้ user ทั่วไปเรียกดู info ของระบบได้
 *    โดยไม่ต้องขอสิทธิ์ sudo ทุกครั้ง"
 *
 * จุดที่ผู้เรียนต้องสังเกตเอง (ไม่บอกตรงๆ):
 *   - binary นี้มี SUID bit (ls -la จะเห็น permission -rwsr-xr-x root root)
 *   - มันเรียกคำสั่ง "ls" ด้วยชื่อล้วนๆ ไม่ใส่ full path (/bin/ls)
 *     -> execlp จะค้นหา "ls" จาก $PATH ที่ผู้เล่นควบคุมได้
 *   - ถ้าผู้เรียนสร้างไฟล์ชื่อ "ls" ปลอมไว้ในโฟลเดอร์ของตัวเอง แล้ววางไว้
 *     หน้า $PATH -> โปรแกรมจะรันไฟล์ปลอมแทน "ด้วยสิทธิ์ root"
 *
 * ---------------------------------------------------------------------------
 * หมายเหตุทางเทคนิค (ทำไมไม่ใช้ system()):
 *   เวอร์ชันแรกใช้ system("ls ...") ซึ่งใช้ไม่ได้จริง 2 เหตุผล:
 *     1) system() เรียกผ่าน /bin/sh (dash) ซึ่ง "reset $PATH" เป็น default
 *        ทำให้ PATH ที่ผู้เล่น export ไปโดนทิ้ง fake ls จึงไม่ถูกเรียก
 *     2) dash ตรวจเจอ EUID != UID แล้ว "ลดสิทธิ์" อัตโนมัติ (ไม่ได้รันเป็น root)
 *   จึงเปลี่ยนมาใช้ setuid(0) + execlp() ซึ่งสะท้อน misconfiguration จริง
 *   ที่พบบ่อยในโลกจริง และทำให้ exploit PATH hijacking ทำงานได้ตามตั้งใจ
 * ---------------------------------------------------------------------------
 */

#include <stdlib.h>
#include <stdio.h>
#include <unistd.h>

int main() {
    printf("=== System Info Utility ===\n");
    printf("Checking /tmp directory contents...\n\n");
    fflush(stdout);

    /*
     * จุดที่ admin ตั้งพลาด (ช่องโหว่):
     *   ยกสิทธิ์ให้ process เป็น root เต็ม (setuid(0)) เพื่อให้ "เห็นไฟล์ครบ"
     *   แล้วเรียก "ls" ด้วยชื่อล้วนๆ ผ่าน execlp ที่พึ่งพา $PATH
     *   -> ผู้เล่นที่คุม $PATH ได้ จะได้รันโค้ดของตัวเองในฐานะ root
     */
    setuid(0);
    setgid(0);

    // execlp ค้นหา "ls" จาก $PATH (ไม่ใช่ full path) — นี่คือช่องโหว่
    execlp("ls", "ls", "-la", "/tmp", (char *)NULL);

    // ถ้า execlp ล้มเหลวเท่านั้นถึงจะมาถึงบรรทัดนี้
    perror("execlp failed");
    return 1;
}
