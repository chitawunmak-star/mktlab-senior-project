"use client";

import { Play, Lock, CheckCircle2 } from "lucide-react";
import { type ChallengeMeta } from "@/lib/api";
import { resolveChallengeImage } from "@/lib/cardImages";

// สีประจำหมวดหมู่ตามที่กำหนดไว้
export const CATEGORY_CONFIG: Record<
  string,
  { badgeBg: string; hoverBg: string }
> = {
  "SQL Injection": {
    badgeBg: "bg-[#842E2E] text-[#F2F4F1]",
    hoverBg: "hover:bg-[#842E2E] hover:text-[#F2F4F1]",
  },
  XSS: {
    badgeBg: "bg-[#A9761A] text-[#F2F4F1]",
    hoverBg: "hover:bg-[#A9761A] hover:text-[#F2F4F1]",
  },
  CSRF: {
    badgeBg: "bg-[#745DC0] text-[#F2F4F1]",
    hoverBg: "hover:bg-[#745DC0] hover:text-[#F2F4F1]",
  },
  IDOR: {
    badgeBg: "bg-[#0B7A72] text-[#F2F4F1]",
    hoverBg: "hover:bg-[#0B7A72] hover:text-[#F2F4F1]",
  },
  "OS / Linux": {
    badgeBg: "bg-[#1C1A16] text-[#F2F4F1]",
    hoverBg: "hover:bg-[#1C1A16] hover:text-[#F2F4F1]",
  },
};

export function getCategoryBadgeClass(cat: string): string {
  return CATEGORY_CONFIG[cat]?.badgeBg ?? "bg-[#31302E] text-[#F2F4F1]";
}

interface ChallengeCardProps {
  challenge: ChallengeMeta & { image?: string; image_url?: string };
  imageOverride?: string;
  onStart?: (id: string) => void;
}

export default function ChallengeCard({
  challenge,
  imageOverride,
  onStart,
}: ChallengeCardProps) {
  const imageSrc = imageOverride || resolveChallengeImage(challenge);

  return (
    <div
      className={`bg-[#F2F4F1] text-[#1C1A16] rounded-2xl overflow-hidden flex flex-col shadow-lg transition-transform ${
        challenge.available ? "hover:-translate-y-1" : "opacity-75"
      }`}
    >
      {/* รูปปกด่านด้านบน */}
      <div className="relative w-full h-44 bg-[#1C1A16] overflow-hidden shrink-0">
        <img
          src={imageSrc}
          alt={challenge.title}
          className="w-full h-full object-cover"
        />
        {/* ป้าย "ผ่านแล้ว" มุมขวาบน — ขึ้นเมื่อ user คนนี้เคยแก้ด่านนี้สำเร็จ */}
        {challenge.solved && (
          <span className="absolute top-2.5 right-2.5 inline-flex items-center gap-1 bg-[#0B7A72] text-[#F2F4F1] text-[10px] font-bold px-2.5 py-1 rounded-md shadow-md">
            <CheckCircle2 className="w-3 h-3" />
            ผ่านแล้ว
          </span>
        )}
      </div>

      {/* เนื้อหาด้านล่างของการ์ด */}
      <div className="p-5 flex-1 flex flex-col">
        {/* ป้ายหมวดหมู่ */}
        <div className="mb-2.5">
          <span
            className={`inline-block text-[10px] font-bold px-3 py-1 rounded-md ${getCategoryBadgeClass(
              challenge.category,
            )}`}
          >
            {challenge.category}
          </span>
        </div>

        {/* ชื่อด่าน */}
        <h3 className="text-lg md:text-xl font-bold text-[#842E2E] leading-snug">
          {challenge.title}
        </h3>

        {/* เส้นประคั่น */}
        <div className="border-b-2 border-dashed border-[#BEBEBE] my-3" />

        {/* คำอธิบายด่าน */}
        <p className="text-xs font-bold text-[#1C1A16] leading-relaxed flex-1 mb-5">
          {challenge.description}
        </p>

        {/* ปุ่มเริ่มเล่น มุมขวาล่าง */}
        <div className="flex justify-end mt-auto">
          {challenge.available ? (
            <button
              type="button"
              onClick={() => onStart?.(challenge.id)}
              className="inline-flex items-center justify-center gap-1.5 bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-xs px-6 py-2 rounded-lg transition-colors cursor-pointer"
            >
              <Play className="w-3.5 h-3.5 fill-current" />
              {challenge.solved ? "เล่นอีกครั้ง" : "เริ่ม"}
            </button>
          ) : (
            <div className="inline-flex items-center justify-center gap-1.5 bg-[#BEBEBE] text-[#31302E] font-bold text-xs px-5 py-2 rounded-lg select-none">
              <Lock className="w-3.5 h-3.5" />
              เร็วๆ นี้
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
