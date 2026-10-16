"use client";

import { useState } from "react";
import Link from "next/link";
import {
  GraduationCap,
  Database,
  TerminalSquare,
  Code2,
  Files,
  ChevronDown,
  Target,
  Lightbulb,
  Wrench,
  ShieldCheck,
  Play,
  type LucideIcon,
} from "lucide-react";

type Lesson = {
  id: string;
  title: string;
  category: string;
  badge: string; // สี tailwind ของ badge
  difficulty: string;
  icon: LucideIcon;
  challengeId: string | null; // ลิงก์ไป lab (null = บทปูพื้นฐาน)
  what: string; // มันคืออะไร + เปรียบเทียบ
  why: string; // ทำไมถึงเกิด
  how: string[]; // ขั้นตอนวิธีเจาะ
  payload?: string; // ตัวอย่าง
  defend: string; // ป้องกัน
};

const LESSONS: Lesson[] = [
  {
    id: "intro",
    title: "ปูพื้นฐาน: เพนเทสคืออะไร?",
    category: "เริ่มที่นี่",
    badge: "bg-[#0B7A72] text-[#F2F4F1]",
    difficulty: "อ่านก่อนเลย",
    icon: GraduationCap,
    challengeId: null,
    what:
      "Penetration Testing (เพนเทส) คือการ \"สวมบทเป็นแฮกเกอร์\" เพื่อหาช่องโหว่ในระบบ ก่อนที่คนร้ายตัวจริงจะเจอ — เหมือนจ้างช่างมาลองงัดบ้านเราดู ว่าประตูหน้าต่างตรงไหนล็อกไม่แน่น จะได้ซ่อมก่อนโจรมา",
    why:
      "ช่องโหว่ส่วนใหญ่เกิดจากระบบ \"เชื่อสิ่งที่ผู้ใช้พิมพ์เข้ามามากเกินไป\" โดยไม่ตรวจสอบให้ดี หน้าที่ของเราคือหาจุดที่ความเชื่อใจนั้นถูกหลอกได้",
    how: [
      "แต่ละด่าน (challenge) มีช่องโหว่ซ่อนอยู่ 1 อย่าง",
      "เป้าหมายคือหา \"Flag\" — ข้อความลับหน้าตาแบบ FLAG{...} ที่จะโผล่มาเมื่อเจาะสำเร็จ",
      "เอา Flag ที่ได้ไปใส่ในช่อง \"ส่ง Flag\" บนหน้าเล่น เพื่อผ่านด่าน",
    ],
    defend:
      "ทุกบทเรียนจะมีหัวข้อ \"ป้องกันยังไง\" เสมอ — เพราะการเรียนเจาะระบบก็เพื่อเรียนรู้วิธีปิดช่องโหว่นั่นเอง",
  },
  {
    id: "sqli",
    title: "SQL Injection — หลอกฐานข้อมูล",
    category: "SQL Injection",
    badge: "bg-[#842E2E] text-[#F2F4F1]",
    difficulty: "ง่าย",
    icon: Database,
    challengeId: "sqli-login",
    what:
      "ฐานข้อมูล (database) คือ \"สมุดทะเบียน\" ที่เก็บข้อมูลผู้ใช้ เวลาเราล็อกอิน เว็บจะเอา username/password ของเราไป \"ถาม\" ฐานข้อมูลว่ามีคนนี้จริงไหม SQL Injection คือการแอบเติมคำสั่งพิเศษลงในช่องกรอก เพื่อหลอกให้ฐานข้อมูลตอบว่า \"ใช่\" ทั้งที่เราไม่รู้รหัสผ่านจริง",
    why:
      "เพราะเว็บเอาสิ่งที่เราพิมพ์ ไปต่อเป็นประโยคคำสั่งตรงๆ โดยไม่แยกว่าอันไหนคือ \"ข้อมูล\" อันไหนคือ \"คำสั่ง\" เราเลยแทรกคำสั่งเข้าไปได้ เหมือนเขียนต่อท้ายใบคำขอว่า \"...หรือใครก็ได้\" ให้ รปภ. อ่านแล้วปล่อยผ่าน",
    how: [
      "หาช่องกรอก เช่น ฟอร์ม login",
      "ลองพิมพ์เครื่องหมาย ' (ฟันหนู) ลงไป — ถ้าเว็บ error แปลก ๆ แสดงว่ามีช่องโหว่",
      "ใส่ payload ที่ทำให้เงื่อนไขเป็นจริงเสมอ เพื่อข้ามการเช็ครหัส",
    ],
    payload: "Username:  admin' --\nPassword:  (อะไรก็ได้)",
    defend:
      "ใช้ \"Parameterized Query\" คือแยกคำสั่งกับข้อมูลออกจากกันคนละช่อง ฐานข้อมูลจะมองสิ่งที่เราพิมพ์เป็น \"ข้อความ\" เสมอ ไม่ใช่คำสั่ง",
  },
  {
    id: "privesc",
    title: "Privilege Escalation — จากผู้ใช้ธรรมดาเป็นแอดมิน",
    category: "OS / Linux",
    badge: "bg-[#1C1A16] text-[#F2F4F1]",
    difficulty: "ปานกลาง",
    icon: TerminalSquare,
    challengeId: "suid-privesc",
    what:
      "ในระบบ Linux มี \"ผู้ใช้ธรรมดา\" กับ \"root\" (แอดมินสูงสุด ทำได้ทุกอย่าง) ปกติเราเข้าไปได้แค่สิทธิ์ต่ำ Privilege Escalation คือการหาวิธียกระดับตัวเองจากผู้ใช้ธรรมดา ให้กลายเป็น root — เหมือนเข้าตึกมาด้วยบัตรพนักงานธรรมดา แล้วหาวิธีได้บัตรผู้จัดการที่เปิดได้ทุกห้อง",
    why:
      "บางโปรแกรมถูกตั้งค่าพิเศษ (เรียกว่า SUID) ให้ \"รันด้วยสิทธิ์ root เสมอ\" แม้ผู้ใช้ธรรมดาจะเป็นคนสั่ง ถ้าโปรแกรมนั้นเผลอไปเรียกคำสั่งอื่นแบบไม่ระวัง เราก็หลอกให้มันรันคำสั่งของเราด้วยสิทธิ์ root ได้",
    how: [
      "ส่องหาโปรแกรม SUID ด้วยคำสั่ง  ls -la  หรือ  find / -perm -4000",
      "ดูว่าโปรแกรมนั้นเรียกคำสั่งอื่น (เช่น ls) แบบไม่ระบุที่อยู่เต็มไหม",
      "สร้างคำสั่งปลอมชื่อเดียวกัน แล้วแก้ตัวแปร PATH ให้ระบบวิ่งมาเจอของเราก่อน",
    ],
    payload:
      '# สร้างคำสั่งปลอมชื่อ ls ที่เปิด shell\necho "/bin/bash" > /tmp/ls\nchmod +x /tmp/ls\nexport PATH=/tmp:$PATH\nsysinfo   # โปรแกรม SUID จะเผลอรัน ls ปลอมของเราด้วยสิทธิ์ root',
    defend:
      "ในโปรแกรมให้ระบุที่อยู่เต็มของคำสั่งเสมอ (เช่น /bin/ls) และอย่าตั้ง SUID ให้โปรแกรมพร่ำเพรื่อ",
  },
  {
    id: "xss",
    title: "XSS — ฝังสคริปต์ในเว็บ",
    category: "XSS",
    badge: "bg-[#FFB020] text-[#1C1A16]",
    difficulty: "ปานกลาง",
    icon: Code2,
    challengeId: "stored-xss",
    what:
      "XSS คือการฝัง \"สคริปต์\" (โค้ดเล็กๆ) ลงในเว็บ เพื่อให้มันทำงานในเบราว์เซอร์ของคนอื่นที่เปิดหน้านั้น แบบ Stored XSS คือสคริปต์ถูกเก็บไว้ (เช่นในช่องคอมเมนต์) แล้วเด้งใส่ทุกคนที่เข้ามาดู — เหมือนแปะกับดักไว้บนบอร์ดประกาศ ใครเดินมาอ่านก็โดน",
    why:
      "เว็บเอาข้อความที่เราพิมพ์มาแสดงตรงๆ โดยไม่ \"ถอดเขี้ยว\" เครื่องหมาย < > ก่อน เบราว์เซอร์เลยเข้าใจผิดว่าข้อความของเราเป็นโค้ดที่ต้องรันจริง",
    how: [
      "หาช่องที่พิมพ์แล้วคนอื่นเห็นด้วย เช่น ช่องคอมเมนต์",
      "ลองพิมพ์  <script>alert(1)</script>  — ถ้ามีกล่องเด้งขึ้นมา แสดงว่าช่องโหว่ทำงาน",
      "เปลี่ยนเป็น payload ที่ขโมย cookie ของเหยื่อ (เช่นแอดมินที่มาดูบอร์ด)",
    ],
    payload: "<script>new Image().src='/steal?c='+document.cookie</script>",
    defend:
      "ก่อนเอาข้อความของผู้ใช้ไปแสดง ให้ \"escape\" เครื่องหมายพิเศษก่อนเสมอ (< กลายเป็น &lt;) เบราว์เซอร์จะมองเป็นข้อความธรรมดา ไม่ใช่โค้ด",
  },
  {
    id: "idor",
    title: "IDOR — แอบดูข้อมูลคนอื่น",
    category: "IDOR",
    badge: "bg-[#0B7A72] text-[#F2F4F1]",
    difficulty: "ง่าย",
    icon: Files,
    challengeId: "idor-files",
    what:
      "IDOR คือเว็บให้เราดูข้อมูลของตัวเองผ่าน \"เลข ID\" เช่น /invoice/1004 แต่ลืมเช็คว่าเลขนั้นเป็นของเราจริงไหม พอเราลองเปลี่ยนเลข ก็เห็นข้อมูลของคนอื่นได้เลย — เหมือนตู้ล็อกเกอร์ที่กุญแจดอกเดียวเปิดได้ทุกตู้ แค่เปลี่ยนหมายเลข",
    why:
      "เว็บเชื่อว่า \"ถ้า URL ส่งเลขนี้มา ก็แปลว่าคนนี้มีสิทธิ์ดู\" โดยไม่ตรวจว่าเลขนั้นเป็นของคนที่ล็อกอินอยู่จริงหรือเปล่า",
    how: [
      "สังเกต URL ว่ามีเลข ID อยู่ไหม เช่น /invoice/1004",
      "ลองเปลี่ยนเลขเป็นค่าอื่น เช่น 1003, 1002, ไล่ไปจนถึง 1",
      "ดูว่าเห็นข้อมูลของคนอื่นโผล่มาไหม (ข้อมูลที่ไม่ควรเห็น)",
    ],
    payload: "/invoice/1004   →   เปลี่ยนเป็น   →   /invoice/1",
    defend:
      "ทุกครั้งที่จะแสดงข้อมูล ให้เช็คก่อนเสมอว่า \"ข้อมูลชิ้นนี้เป็นของผู้ใช้ที่ล็อกอินอยู่จริงไหม\" ไม่ใช่เชื่อเลขจาก URL ตรงๆ",
  },
];

function Section({
  icon: Icon,
  title,
  color,
  children,
}: {
  icon: LucideIcon;
  title: string;
  color: string;
  children: React.ReactNode;
}) {
  return (
    <div className="mb-4">
      <div className={`flex items-center gap-2 font-bold text-sm mb-1.5 ${color}`}>
        <Icon className="w-4 h-4" />
        {title}
      </div>
      <div className="text-sm text-[#F2F4F1]/90 leading-relaxed">{children}</div>
    </div>
  );
}

export default function LearningPathPage() {
  // เปิดบทปูพื้นฐานไว้ก่อนเป็นค่าเริ่มต้น
  const [openId, setOpenId] = useState<string | null>("intro");

  return (
    <div>
      {/* Header */}
      <div className="mb-4">
        <div className="text-xs font-bold text-[#0B7A72] mb-0.5">
          root@mktlab:~$ cat lessons/
        </div>
        <h1 className="text-4xl md:text-5xl font-bold text-[#842E2E] tracking-tight">
          LEARNING PATH
        </h1>
      </div>

      <p className="text-[#31302E] font-bold mb-6 max-w-[760px]">
        อ่านบทเรียนพวกนี้ก่อนลงมือทำ lab ได้เลยว่าแต่ละช่องโหว่คืออะไรเกิดได้ยังไงและลงมือทำยังไงกดที่หัวข้อ 
         เพื่อเปิดอ่าน 👇
      </p>

      <div className="flex flex-col gap-3 max-w-[820px]">
        {LESSONS.map((lesson) => {
          const Icon = lesson.icon;
          const open = openId === lesson.id;
          return (
            <div
              key={lesson.id}
              className="bg-[#31302E] text-[#F2F4F1] rounded-2xl overflow-hidden"
            >
              {/* หัวข้อ (กดเปิด-ปิด) */}
              <button
                type="button"
                onClick={() => setOpenId(open ? null : lesson.id)}
                className="w-full flex items-center gap-4 p-5 text-left cursor-pointer hover:bg-[#3a3936] transition-colors"
              >
                <div className="w-11 h-11 rounded-xl bg-[#1C1A16] flex items-center justify-center shrink-0">
                  <Icon className="w-5 h-5 text-[#FFB020]" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap mb-1">
                    <span
                      className={`text-[11px] font-bold px-2 py-0.5 rounded-md ${lesson.badge}`}
                    >
                      {lesson.category}
                    </span>
                    <span className="text-[11px] font-bold text-[#FFB020]">
                      {lesson.difficulty}
                    </span>
                  </div>
                  <h3 className="text-lg font-bold leading-tight">
                    {lesson.title}
                  </h3>
                </div>
                <ChevronDown
                  className={`w-5 h-5 shrink-0 transition-transform ${
                    open ? "rotate-180" : ""
                  }`}
                />
              </button>

              {/* เนื้อหา */}
              {open && (
                <div className="px-5 pb-5 pt-1 border-t border-[#1C1A16]">
                  <div className="pt-4">
                    <Section icon={Target} title="มันคืออะไร" color="text-[#FFB020]">
                      {lesson.what}
                    </Section>

                    <Section
                      icon={Lightbulb}
                      title="ทำไมถึงเกิดช่องโหว่นี้"
                      color="text-[#FFB020]"
                    >
                      {lesson.why}
                    </Section>

                    <Section
                      icon={Wrench}
                      title={lesson.challengeId ? "วิธีลงมือทำ" : "ทำยังไง"}
                      color="text-[#FFB020]"
                    >
                      <ol className="list-decimal list-inside space-y-1">
                        {lesson.how.map((step, i) => (
                          <li key={i}>{step}</li>
                        ))}
                      </ol>
                    </Section>

                    {lesson.payload && (
                      <div className="mb-4">
                        <div className="text-xs font-bold text-[#F2F4F1]/60 mb-1.5">
                          ตัวอย่าง
                        </div>
                        <pre className="bg-[#1C1A16] text-[#4ADE80] rounded-xl p-4 text-xs font-mono overflow-x-auto whitespace-pre-wrap">
                          {lesson.payload}
                        </pre>
                      </div>
                    )}

                    <Section
                      icon={ShieldCheck}
                      title="ป้องกันยังไง"
                      color="text-[#0B7A72]"
                    >
                      {lesson.defend}
                    </Section>

                    {/* ปุ่มไปลอง lab (บทปูพื้นฐานลิงก์ไปหน้ารวม) */}
                    <Link
                      href={
                        lesson.challengeId
                          ? `/challenges/${lesson.challengeId}/play`
                          : "/challenges"
                      }
                      className="inline-flex items-center gap-2 bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-sm py-2.5 px-5 rounded-lg transition-colors mt-1"
                    >
                      <Play className="w-4 h-4" />
                      {lesson.challengeId ? "ไปลองทำ Lab" : "ดูด่านทั้งหมด"}
                    </Link>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
