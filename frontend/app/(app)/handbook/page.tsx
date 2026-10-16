"use client";

import { useState } from "react";
import {
  FolderCode,
  Radar,
  Shield,
  KeyRound,
  Zap,
  Code,
  LucideIcon,
} from "lucide-react";

type Usage = {
  label: string;
  code: string;
};

type Command = {
  id: string;
  title: string;
  desc: string;
  usage: Usage[];
};

type Category = {
  id: string;
  label: string;
  icon: LucideIcon;
  commands: Command[];
};

const HANDBOOK_CATEGORIES: Category[] = [
  {
    id: "system",
    label: "SYSTEM & FILES",
    icon: FolderCode,
    commands: [
      {
        id: "apt-get install",
        title: "apt-get install",
        desc: "ใช้ติดตั้งแพ็กเกจหรือเครื่องมือเพิ่มเติมบนระบบที่ใช้ตระกูล Debian/Ubuntu เป็น root หรือใช้ร่วมกับ sudo",
        usage: [
          { label: "ติดตั้งแพ็กเกจ", code: "apt-get install [package name]" },
        ],
      },
      {
        id: "cat",
        title: "cat",
        desc: "แสดงเนื้อหาไฟล์ข้อความออกทางหน้าจอ นิยมใช้เปิดดูไฟล์ flag หรือไฟล์ config อย่างรวดเร็ว",
        usage: [{ label: "อ่านไฟล์", code: "cat [filename]" }],
      },
      {
        id: "cd",
        title: "cd",
        desc: "เปลี่ยนไดเรกทอรีที่กำลังทำงานอยู่ในปัจจุบัน",
        usage: [
          { label: "เข้าโฟลเดอร์", code: "cd [directory]" },
          { label: "กลับไปโฟลเดอร์ก่อนหน้า", code: "cd .." },
        ],
      },
      {
        id: "ls",
        title: "ls",
        desc: "แสดงรายการไฟล์และโฟลเดอร์ในไดเรกทอรีปัจจุบัน",
        usage: [{ label: "แสดงรายการทั้งหมด รวมไฟล์ซ่อน", code: "ls -la" }],
      },
      {
        id: "mkdir",
        title: "mkdir",
        desc: "สร้างไดเรกทอรีใหม่",
        usage: [{ label: "สร้างโฟลเดอร์", code: "mkdir [directory name]" }],
      },
      {
        id: "rm",
        title: "rm",
        desc: "ลบไฟล์หรือโฟลเดอร์ ใช้ด้วยความระมัดระวังเพราะไม่มีถังขยะให้กู้คืน",
        usage: [
          { label: "ลบไฟล์", code: "rm [filename]" },
          { label: "ลบทั้งโฟลเดอร์", code: "rm -rf [directory]" },
        ],
      },
      {
        id: "sudo",
        title: "sudo",
        desc: "รันคำสั่งด้วยสิทธิ์ผู้ดูแลระบบ (root) ชั่วคราว",
        usage: [{ label: "รันคำสั่งแบบ root", code: "sudo [command]" }],
      },
    ],
  },
  {
    id: "network",
    label: "NETWORK RECON",
    icon: Radar,
    commands: [
      {
        id: "nmap",
        title: "nmap",
        desc: "สแกนพอร์ตและบริการที่เปิดอยู่บนเครื่องเป้าหมาย เพื่อสำรวจพื้นผิวการโจมตี (attack surface) ก่อนเริ่มเจาะระบบ",
        usage: [
          { label: "สแกนพอร์ตพื้นฐาน", code: "nmap [target-ip]" },
          { label: "สแกนแบบละเอียด", code: "nmap -sV -A [target-ip]" },
        ],
      },
      {
        id: "nslookup",
        title: "nslookup",
        desc: "ตรวจสอบข้อมูล DNS ของโดเมน เช่น IP ที่โดเมนนั้นชี้ไป",
        usage: [{ label: "ค้นหา IP ของโดเมน", code: "nslookup [domain]" }],
      },
      {
        id: "subfinder",
        title: "subfinder",
        desc: "ค้นหา subdomain ทั้งหมดที่เกี่ยวข้องกับโดเมนเป้าหมาย ใช้ในขั้นตอนสำรวจข้อมูลก่อนเจาะระบบ",
        usage: [{ label: "ค้นหา subdomain", code: "subfinder -d [domain]" }],
      },
      {
        id: "whois",
        title: "whois",
        desc: "ดึงข้อมูลการจดทะเบียนโดเมน เช่น เจ้าของ, วันหมดอายุ, name server",
        usage: [{ label: "ตรวจสอบข้อมูลโดเมน", code: "whois [domain]" }],
      },
      {
        id: "ping",
        title: "ping",
        desc: "ทดสอบว่าเครื่องเป้าหมายตอบสนองในเครือข่ายหรือไม่ และวัดเวลาตอบสนอง (latency)",
        usage: [{ label: "ทดสอบการเชื่อมต่อ", code: "ping [target-ip]" }],
      },
    ],
  },
  {
    id: "scanning",
    label: "VULN SCANNING",
    icon: Shield,
    commands: [
      {
        id: "lynx",
        title: "lynx",
        desc: "เว็บเบราว์เซอร์แบบ text-only ใช้เปิดดูหน้าเว็บผ่าน terminal โดยไม่ต้องมี GUI",
        usage: [{ label: "เปิดเว็บไซต์", code: "lynx [url]" }],
      },
      {
        id: "openssl",
        title: "openssl",
        desc: "เครื่องมือด้าน cryptography ใช้ตรวจสอบใบรับรอง SSL/TLS หรือเข้ารหัส/ถอดรหัสข้อมูล",
        usage: [
          {
            label: "ตรวจสอบ SSL certificate ของเว็บไซต์",
            code: "openssl s_client -connect [host]:443",
          },
        ],
      },
      {
        id: "nuclei",
        title: "nuclei",
        desc: "เครื่องมือสแกนช่องโหว่แบบใช้ template สำเร็จรูป สแกนหาช่องโหว่ที่รู้จักได้อย่างรวดเร็ว",
        usage: [
          {
            label: "สแกนเป้าหมายด้วย template พื้นฐาน",
            code: "nuclei -u [target-url]",
          },
        ],
      },
    ],
  },
  {
    id: "remote",
    label: "REMOTE ACCESS",
    icon: KeyRound,
    commands: [
      {
        id: "ftp",
        title: "ftp",
        desc: "เชื่อมต่อไปยังเซิร์ฟเวอร์ FTP เพื่อโอนย้ายไฟล์ระหว่างเครื่อง",
        usage: [{ label: "เชื่อมต่อเซิร์ฟเวอร์ FTP", code: "ftp [target-ip]" }],
      },
      {
        id: "ssh",
        title: "ssh",
        desc: "เชื่อมต่อเข้าเครื่องระยะไกลอย่างปลอดภัยผ่าน Secure Shell",
        usage: [
          {
            label: "เชื่อมต่อด้วย username",
            code: "ssh [username]@[target-ip]",
          },
        ],
      },
    ],
  },
  {
    id: "attacks",
    label: "ATTACKS",
    icon: Zap,
    commands: [
      {
        id: "hydra",
        title: "hydra",
        desc: "เครื่องมือ crack ระบบ login แบบขนาน รองรับหลาย protocol",
        usage: [
          {
            label: "ใช้งานแบบไม่ระบุ username",
            code: "hydra -T [ip:port] -P [wordlist]",
          },
        ],
      },
      {
        id: "john",
        title: "john (John the Ripper)",
        desc: "เครื่องมือ crack รหัสผ่านจากไฟล์ hash",
        usage: [
          {
            label: "crack ไฟล์ hash ด้วย wordlist เริ่มต้น",
            code: "john [hashfile]",
          },
        ],
      },
      {
        id: "bettercap",
        title: "bettercap",
        desc: "เฟรมเวิร์กสำหรับโจมตีและตรวจสอบเครือข่ายแบบครบวงจร",
        usage: [{ label: "เริ่มโปรแกรม", code: "bettercap" }],
      },
    ],
  },
  {
    id: "scripting",
    label: "SCRIPTING",
    icon: Code,
    commands: [
      {
        id: "python3",
        title: "python3",
        desc: "รันสคริปต์หรือเปิด interactive shell ของ Python 3",
        usage: [{ label: "รันไฟล์สคริปต์", code: "python3 [script.py]" }],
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
          รวมคำสั่งและเครื่องมือที่ใช้บ่อยระหว่างเล่นด่าน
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
