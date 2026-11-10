"use client";

import { useState } from "react";
import { Terminal, Globe, Flag, LucideIcon } from "lucide-react";

type Usage = {
  label: string;
  code: string;
};

type Command = {
  id: string;
  title: string;
  desc: string;
  labs: string[]; // ด่านที่ได้ใช้คำสั่งนี้
  usage: Usage[];
};

type Category = {
  id: string;
  label: string;
  icon: LucideIcon;
  commands: Command[];
};

// ==========================================================================
// เหลือเฉพาะคำสั่ง/เครื่องมือที่ "ใช้จริง" ในด่านของ MKTLAB
//   - TERMINAL : ด่าน SUID Privilege Escalation (เครื่อง lab มีแค่คำสั่ง Linux พื้นฐาน)
//   - BROWSER  : ด่านเว็บทั้ง 5 ด่าน (ใช้เบราว์เซอร์อย่างเดียว ไม่ต้องลงโปรแกรมเพิ่ม)
// labs = ด่านที่ได้ใช้ (แสดงเป็นป้ายใต้ชื่อคำสั่ง) — เพิ่มด่านใหม่แล้วใช้คำสั่งใหม่ ก็เติมที่นี่
// ==========================================================================
const LAB = {
  suid: "SUID Privilege Escalation",
  sqli: "Login Bypass",
  cookie: "Cookie Admin",
  idor: "ใบแจ้งหนี้ของคนอื่น (IDOR)",
  source: "ความลับในซอร์สโค้ด",
  xss: "Stored XSS",
  union: "ค้นหาสินค้า: UNION",
  mass: "แก้โปรไฟล์เป็นแอดมิน",
  debug: "หน้า Error เผยความลับ",
  sudo: "sudo ตั้งค่าพลาด",
};

const HANDBOOK_CATEGORIES: Category[] = [
  {
    id: "terminal",
    label: "TERMINAL (LINUX)",
    icon: Terminal,
    commands: [
      {
        id: "ssh",
        title: "ssh",
        desc: "เข้าเครื่อง lab จาก Terminal ของเครื่องตัวเอง (ใช้แทน Terminal บนหน้าเว็บได้) — IP, พอร์ต และรหัสผ่าน ดูได้ใต้ Terminal ในหน้า lab",
        labs: [LAB.suid, LAB.sudo],
        usage: [{ label: "เชื่อมต่อเครื่อง lab", code: "ssh player@[IP] -p [PORT]" }],
      },
      {
        id: "whoami / id",
        title: "whoami / id",
        desc: "ดูว่าตอนนี้เราเป็นผู้ใช้คนไหน และอยู่กลุ่มอะไร — ใช้เช็กก่อนและหลังยกระดับสิทธิ์ (ถ้าได้ root จะเห็น uid=0)",
        labs: [LAB.suid, LAB.sudo],
        usage: [
          { label: "ชื่อผู้ใช้ปัจจุบัน", code: "whoami" },
          { label: "uid / gid / กลุ่มทั้งหมด", code: "id" },
        ],
      },
      {
        id: "ls",
        title: "ls",
        desc: "แสดงไฟล์และโฟลเดอร์ พร้อมสิทธิ์ของไฟล์ — ถ้าเห็นตัว s แทน x เช่น -rwsr-xr-x แปลว่าไฟล์นั้นมี SUID (รันด้วยสิทธิ์เจ้าของไฟล์)",
        labs: [LAB.suid],
        usage: [
          { label: "แสดงทั้งหมด รวมไฟล์ซ่อน + สิทธิ์", code: "ls -la" },
          { label: "ดูไฟล์ในโฟลเดอร์อื่น", code: "ls -la [directory]" },
        ],
      },
      {
        id: "cd",
        title: "cd",
        desc: "ย้ายไปทำงานในโฟลเดอร์อื่น",
        labs: [LAB.suid],
        usage: [
          { label: "เข้าโฟลเดอร์", code: "cd [directory]" },
          { label: "ถอยกลับหนึ่งชั้น", code: "cd .." },
          { label: "กลับโฟลเดอร์บ้านของตัวเอง", code: "cd ~" },
        ],
      },
      {
        id: "cat",
        title: "cat",
        desc: "แสดงเนื้อหาไฟล์ออกทางหน้าจอ — ใช้เปิดอ่านไฟล์ข้อความ หรือไฟล์ flag เมื่อมีสิทธิ์พอ",
        labs: [LAB.suid, LAB.sudo],
        usage: [{ label: "อ่านไฟล์", code: "cat [filename]" }],
      },
      {
        id: "find",
        title: "find",
        desc: "ค้นหาไฟล์ทั้งเครื่องตามเงื่อนไข เช่น ชื่อ หรือสิทธิ์ของไฟล์ — ใส่ 2>/dev/null เพื่อซ่อนข้อความ Permission denied · ตัวเลือก -exec สั่งรันคำสั่งกับไฟล์ที่เจอได้",
        labs: [LAB.suid, LAB.sudo],
        usage: [
          { label: "หาไฟล์จากชื่อ", code: 'find / -name "[ชื่อไฟล์]" 2>/dev/null' },
          { label: "หาไฟล์ที่มี SUID bit", code: "find / -perm -4000 -type f 2>/dev/null" },
          { label: "รันคำสั่งกับไฟล์ที่เจอ", code: "find [path] -name \"[ชื่อไฟล์]\" -exec [command] {} \\;" },
        ],
      },
      {
        id: "sudo",
        title: "sudo",
        desc: "รันคำสั่งด้วยสิทธิ์ของผู้ใช้อื่น (ปกติคือ root) ตามกฎที่ผู้ดูแลระบบตั้งไว้ — sudo -l ดูว่าเรารันอะไรได้บ้าง เป็นคำสั่งแรกที่ควรลองเมื่อได้ shell",
        labs: [LAB.sudo],
        usage: [
          { label: "ดูสิทธิ์ sudo ของตัวเอง", code: "sudo -l" },
          { label: "รันคำสั่งในฐานะ root", code: "sudo [command]" },
        ],
      },
      {
        id: "mkdir",
        title: "mkdir",
        desc: "สร้างโฟลเดอร์ใหม่ — โฟลเดอร์ /tmp เป็นที่ที่ผู้ใช้ทุกคนเขียนไฟล์ได้",
        labs: [LAB.suid],
        usage: [{ label: "สร้างโฟลเดอร์ (มีอยู่แล้วก็ไม่ error)", code: "mkdir -p [directory]" }],
      },
      {
        id: "echo",
        title: "echo",
        desc: "พิมพ์ข้อความออกจอ หรือใช้ร่วมกับ > / >> เพื่อเขียนข้อความลงไฟล์",
        labs: [LAB.suid],
        usage: [
          { label: "เขียนทับไฟล์ (สร้างไฟล์ใหม่)", code: "echo '[ข้อความ]' > [filename]" },
          { label: "ต่อท้ายไฟล์", code: "echo '[ข้อความ]' >> [filename]" },
        ],
      },
      {
        id: "chmod",
        title: "chmod",
        desc: "เปลี่ยนสิทธิ์ของไฟล์ — ไฟล์สคริปต์ต้องมีสิทธิ์ execute (x) ก่อนถึงจะสั่งรันได้",
        labs: [LAB.suid],
        usage: [{ label: "ทำให้ไฟล์รันได้", code: "chmod +x [filename]" }],
      },
      {
        id: "PATH / which",
        title: "$PATH / which",
        desc: "$PATH คือรายชื่อโฟลเดอร์ที่ระบบไล่หาโปรแกรมตามลำดับ เวลาเราพิมพ์ชื่อคำสั่งเฉยๆ (เช่น ls) — which บอกว่าคำสั่งนั้นถูกหาเจอที่ไหน",
        labs: [LAB.suid],
        usage: [
          { label: "ดูค่า PATH ปัจจุบัน", code: "echo $PATH" },
          { label: "เพิ่มโฟลเดอร์ไว้หน้าสุดของ PATH", code: "export PATH=[directory]:$PATH" },
          { label: "คำสั่งนี้ถูกเรียกจากไฟล์ไหน", code: "which [command]" },
        ],
      },
    ],
  },
  {
    id: "browser",
    label: "BROWSER (WEB)",
    icon: Globe,
    commands: [
      {
        id: "เปิดแท็บใหม่",
        title: "เปิดแท็บใหม่",
        desc: "กดปุ่ม \"เปิดแท็บใหม่\" ในหน้า lab เพื่อเปิดเว็บเป้าหมายเต็มจอ — แก้ URL ได้เอง และใช้ View Source / DevTools ได้สะดวกกว่าในกรอบ",
        labs: [LAB.sqli, LAB.cookie, LAB.idor, LAB.source, LAB.xss, LAB.union, LAB.mass, LAB.debug],
        usage: [{ label: "ที่อยู่เว็บเป้าหมาย", code: "http://[IP]:[PORT]/" }],
      },
      {
        id: "View Source",
        title: "View Source",
        desc: "ดูโค้ด HTML ต้นฉบับของหน้าเว็บ — คอมเมนต์ ลิงก์ หรือข้อมูลที่ไม่แสดงบนจอมักซ่อนอยู่ตรงนี้",
        labs: [LAB.source, LAB.xss],
        usage: [
          { label: "คีย์ลัด (Windows / Mac)", code: "Ctrl + U  /  Cmd + Option + U" },
          { label: "พิมพ์หน้า URL", code: "view-source:http://[IP]:[PORT]/" },
        ],
      },
      {
        id: "robots.txt",
        title: "robots.txt",
        desc: "ไฟล์มาตรฐานที่บอก search engine ว่าห้ามเก็บหน้าไหน — แต่คนทั่วไปก็เปิดอ่านได้ จึงมักเผลอบอกที่อยู่ของหน้าที่อยากซ่อน",
        labs: [LAB.source],
        usage: [{ label: "เปิดดู", code: "http://[IP]:[PORT]/robots.txt" }],
      },
      {
        id: "DevTools",
        title: "DevTools",
        desc: "เครื่องมือนักพัฒนาในเบราว์เซอร์ — แท็บ Elements ดู HTML ที่แสดงอยู่, Network ดูคำขอที่ส่งไปเซิร์ฟเวอร์, Console รัน JavaScript",
        labs: [LAB.cookie, LAB.source, LAB.xss, LAB.mass],
        usage: [
          { label: "เปิด DevTools", code: "F12  /  Ctrl + Shift + I" },
          { label: "เปิดหน้า Console ตรงๆ", code: "Ctrl + Shift + J" },
        ],
      },
      {
        id: "Cookies",
        title: "Cookies",
        desc: "ข้อมูลเล็กๆ ที่เว็บฝากไว้ในเบราว์เซอร์ เช่น session หรือสถานะผู้ใช้ — ดูและแก้ค่าได้เองใน DevTools (ดับเบิลคลิกที่ช่อง Value) แล้วรีเฟรชหน้า",
        labs: [LAB.cookie, LAB.xss],
        usage: [
          { label: "Chrome / Edge", code: "F12 > Application > Cookies" },
          { label: "Firefox", code: "F12 > Storage > Cookies" },
          { label: "อ่าน cookie ด้วย JavaScript (Console)", code: "document.cookie" },
        ],
      },
      {
        id: "URL / Parameter",
        title: "URL / Parameter",
        desc: "ตัวเลขหรือค่าใน URL คือข้อมูลที่ส่งไปให้เซิร์ฟเวอร์ — ลองเปลี่ยนค่าแล้วดูว่าเว็บตรวจสิทธิ์ก่อนแสดงข้อมูลหรือไม่",
        labs: [LAB.idor, LAB.union, LAB.debug],
        usage: [
          { label: "ค่าในพาธ", code: "http://[IP]:[PORT]/[path]/[ID]" },
          { label: "ค่าหลังเครื่องหมาย ?", code: "http://[IP]:[PORT]/[path]?[name]=[value]" },
        ],
      },
      {
        id: "ทดสอบ input",
        title: "ทดสอบ input",
        desc: "ลองใส่อักขระพิเศษหรือข้อมูลผิดชนิดในช่องกรอกข้อมูล แล้วสังเกตว่าเว็บ error แสดงผลแปลกไป หรือทำงานตามโค้ดที่เราใส่ — เป็นสัญญาณว่าเว็บไม่กรอง input",
        labs: [LAB.sqli, LAB.xss, LAB.union, LAB.debug],
        usage: [
          { label: "อักขระที่มีความหมายใน SQL", code: "'   \"   --   #" },
          { label: "ดูว่าเว็บแสดง HTML ที่เราพิมพ์ไหม", code: "<b>test</b>" },
          { label: "ส่งตัวอักษรในช่องที่ควรเป็นตัวเลข", code: "?id=abc" },
        ],
      },
      {
        id: "Console / fetch",
        title: "Console / fetch",
        desc: "ส่งคำขอไปที่ API ของเว็บเองจากแท็บ Console — ไม่ต้องผ่านฟอร์ม จึงกำหนดข้อมูลที่ส่งได้ทุกช่อง (ดูรูปแบบคำขอจริงได้ในแท็บ Network ก่อน)",
        labs: [LAB.mass],
        usage: [
          { label: "ดูข้อมูลที่ API ตอบกลับ", code: "fetch('/api/[path]').then(r => r.json()).then(console.log)" },
          {
            label: "ส่งข้อมูล JSON ด้วย POST",
            code: "fetch('/api/[path]', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ [key]: '[value]' }) })",
          },
        ],
      },
    ],
  },
];

function CodeBlock({ label, code }: { label: string; code: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="mb-5 last:mb-0">
      <div className="text-sm font-bold text-[#F2F4F1] mb-3">{label}</div>
      <div className="bg-[#BEBEBE] rounded-lg px-5 py-2.5 flex justify-between items-center gap-4">
        <span className="text-sm font-bold text-[#842E2E] whitespace-pre-wrap break-all">
          {code}
        </span>
        <button
          type="button"
          onClick={handleCopy}
          className="bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#1C1A16] font-bold text-xs px-5 py-2 rounded-md cursor-pointer shrink-0 transition-colors"
        >
          {copied ? "COPIED" : "COPY"}
        </button>
      </div>
    </div>
  );
}

export default function HandbookPage() {
  const [activeCommand, setActiveCommand] = useState<Command>(
    HANDBOOK_CATEGORIES[0].commands[0],
  );

  return (
    <div>
      {/* Header */}
      <div className="mb-7">
        <div className="text-xs font-bold text-[#0B7A72] mb-0.5">
          root@mktlab:~$ status
        </div>
        <h1 className="text-4xl md:text-5xl font-bold text-[#842E2E] tracking-tight">
          HANDBOOK
        </h1>
        <p className="text-[#1C1A16] font-bold text-base mt-2">
          รวมคำสั่งและเครื่องมือที่ใช้จริงในด่านของ MKTLAB
        </p>
      </div>

      {/* 2 Columns Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-[270px_1fr] gap-8 items-start">
        {/* Left Sidebar */}
        <div className="bg-[#31302E] text-[#F2F4F1] rounded-2xl p-5 min-h-[540px] max-h-[680px] overflow-y-auto">
          {HANDBOOK_CATEGORIES.map((cat) => {
            const Icon = cat.icon;
            return (
              <div key={cat.id} className="mb-6 last:mb-0">
                <div className="text-xs font-bold tracking-wider text-[#F2F4F1] uppercase px-2 pb-2.5 flex items-center gap-2">
                  <Icon className="w-4 h-4 text-[#A9761A]" />
                  {cat.label}
                </div>

                <div className="flex flex-col gap-1">
                  {cat.commands.map((cmd) => {
                    const isActive = activeCommand.id === cmd.id;
                    return (
                      <button
                        key={cmd.id}
                        type="button"
                        onClick={() => setActiveCommand(cmd)}
                        className={`text-xs px-4 py-2.5 rounded-lg cursor-pointer transition-colors text-left font-bold ${
                          isActive
                            ? "bg-[#BEBEBE] text-[#1C1A16]"
                            : "text-[#F2F4F1] hover:bg-[#1C1A16]/60"
                        }`}
                      >
                        {cmd.id}
                      </button>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>

        {/* Right Content Box */}
        <div className="bg-[#31302E] text-[#F2F4F1] rounded-2xl p-8 md:p-10 min-h-[380px]">
          <h2 className="text-2xl md:text-[26px] font-bold text-[#FFB020] mb-4">
            {activeCommand.title}
          </h2>
          <p className="text-[#F2F4F1] text-sm font-bold leading-relaxed max-w-[640px]">
            {activeCommand.desc}
          </p>

          {/* ใช้ในด่านไหนบ้าง */}
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-bold text-[#F2F4F1]/60">
              <Flag className="w-3.5 h-3.5 text-[#A9761A]" />
              ใช้ในด่าน
            </span>
            {activeCommand.labs.map((lab) => (
              <span
                key={lab}
                className="text-[11px] font-bold px-2.5 py-1 rounded-md bg-[#1C1A16] text-[#FFB020]"
              >
                {lab}
              </span>
            ))}
          </div>

          <div className="mt-4">
            {activeCommand.usage.map((u, idx) => (
              <CodeBlock key={idx} label={u.label} code={u.code} />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
