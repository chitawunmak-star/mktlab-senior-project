"use client";

import Link from "next/link";
import { FileText } from "lucide-react";
import CoverImage from "./CoverImage";

interface LearningCardProps {
  href: string;
  title: string;
  cover?: string;
}

export default function LearningCard({
  href,
  title,
  cover,
}: LearningCardProps) {
  return (
    <Link
      href={href}
      title={title}
      className="group flex w-full flex-col overflow-hidden rounded-2xl bg-[#F2F4F1] shadow-lg transition-transform duration-200 hover:-translate-y-1 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#FFB020]"
    >
      {/* รูปปก: ถ้าแอดมินยังไม่ใส่ จะเป็นพื้นเข้ม + ไอคอนเอกสาร */}
      <div className="aspect-[149/117] w-full shrink-0 overflow-hidden bg-[#1C1A16]">
        {cover ? (
          // แสดงรูปเต็ม ไม่ครอป (รูปแนวนอน/มีตัวหนังสือจะไม่ถูกตัดขอบ)
          <CoverImage src={cover} />
        ) : (
          <div className="flex h-full w-full items-center justify-center">
            <FileText
              className="h-10 w-10 text-[#BEBEBE]/40"
              aria-hidden="true"
            />
          </div>
        )}
      </div>

      {/* ชื่อบทเรียน: ตัดที่ 2 บรรทัด การ์ดทุกใบจึงสูงเท่ากัน */}
      <h3 className="flex min-h-[88px] items-center px-5 py-3 text-lg font-bold leading-snug text-[#842E2E] lg:text-xl">
        <span className="line-clamp-2">{title}</span>
      </h3>
    </Link>
  );
}
