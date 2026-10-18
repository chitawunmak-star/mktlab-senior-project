"use client";

import Link from "next/link";
import { SVG_ASSETS } from "@/lib/assets";

interface DocumentItemProps {
  href: string;
  title: string;
  iconSrc?: string;
}

export default function DocumentItem({
  href,
  title,
  iconSrc = SVG_ASSETS.documentIcon,
}: DocumentItemProps) {
  // ถ้าชื่อบทเรียนยังไม่ได้ลงท้ายด้วย .txt ให้เติม .txt ต่อท้ายอัตโนมัติ
  const displayName = title.endsWith(".txt") ? title : `${title}.txt`;

  return (
    <Link
      href={href}
      className="group flex flex-col items-center gap-3.5 max-w-[190px] cursor-pointer select-none"
    >
      {/* ตัวไอคอนเอกสาร มี Animation ลอยขึ้นเล็กน้อยตอนชี้เมาส์ */}
      <div className="transition-transform duration-200 group-hover:-translate-y-2 group-hover:scale-105">
        <img
          src={iconSrc}
          alt={displayName}
          className="w-16 h-20 object-contain drop-shadow-md"
        />
      </div>

      {/* ชื่อไฟล์ใต้ไอคอน */}
      <span className="text-[#F2F4F1] font-bold text-sm md:text-[15px] text-center leading-snug group-hover:text-[#FFB020] transition-colors">
        {displayName}
      </span>
    </Link>
  );
}
