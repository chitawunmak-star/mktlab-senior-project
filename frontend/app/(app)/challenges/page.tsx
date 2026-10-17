"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Target, Zap, Lock } from "lucide-react";
import { apiChallenges, type ChallengeMeta } from "@/lib/api";

// สีป้ายหมวดที่กำหนดเอง (หมวดหลักได้สีประจำ)
const CATEGORY_STYLE: Record<string, string> = {
  "SQL Injection": "bg-[#842E2E] text-[#F2F4F1]",
  XSS: "bg-[#FFB020] text-[#1C1A16]",
  CSRF: "bg-[#A9761A] text-[#F2F4F1]",
  IDOR: "bg-[#0B7A72] text-[#F2F4F1]",
  "OS / Linux": "bg-[#1C1A16] text-[#F2F4F1]",
};

// จานสีสำรองสำหรับหมวดใหม่ (ที่ admin เพิ่มเอง) — เลือกจากชื่อหมวดแบบคงที่
// หมวดเดียวกันจะได้สีเดิมเสมอ ไม่สุ่มใหม่ทุกครั้ง
const FALLBACK_PALETTE = [
  "bg-[#2E5A84] text-[#F2F4F1]", // น้ำเงิน
  "bg-[#4A6D4E] text-[#F2F4F1]", // เขียวมอส
  "bg-[#6E4B8A] text-[#F2F4F1]", // ม่วง
  "bg-[#6E4B3A] text-[#F2F4F1]", // น้ำตาล
  "bg-[#A9761A] text-[#F2F4F1]", // ส้มทอง
  "bg-[#3A6E6A] text-[#F2F4F1]", // เขียวน้ำทะเล
];

// แปลงชื่อหมวดเป็นตัวเลขคงที่ (hash ง่ายๆ) เพื่อเลือกสีจากจาน
function hashString(s: string): number {
  let h = 0;
  for (let i = 0; i < s.length; i++) {
    h = (h * 31 + s.charCodeAt(i)) >>> 0;
  }
  return h;
}

function categoryBadge(cat: string): string {
  if (CATEGORY_STYLE[cat]) return CATEGORY_STYLE[cat];
  // หมวดใหม่ -> เลือกสีจากจานแบบคงที่ตามชื่อ
  return FALLBACK_PALETTE[hashString(cat) % FALLBACK_PALETTE.length];
}

// แปลงระดับความยาก (1-3) เป็นข้อความไทย
const DIFF_LABEL: Record<number, string> = {
  1: "ง่าย",
  2: "ปานกลาง",
  3: "ยาก",
};

export default function ChallengesPage() {
  const router = useRouter();
  const [challenges, setChallenges] = useState<ChallengeMeta[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // ดึงรายการด่านทั้งหมดจาก backend (endpoint นี้ไม่ต้อง login)
  useEffect(() => {
    apiChallenges()
      .then((res) => setChallenges(res.challenges))
      .catch((err) =>
        setError(err instanceof Error ? err.message : "โหลดรายการด่านไม่สำเร็จ")
      )
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      {/* Header */}
      <div className="mb-6">
        <div className="text-xs font-bold text-[#0B7A72] mb-0.5">
          root@mktlab:~$ ls challenges/
        </div>
        <h1 className="text-4xl md:text-5xl font-bold text-[#842E2E] tracking-tight">
          CHALLENGES
        </h1>
      </div>

      {/* สถานะโหลด / พลาด */}
      {loading && (
        <div className="py-16 text-center font-bold text-[#31302E]">
          กำลังโหลดรายการด่าน...
        </div>
      )}
      {!loading && error && (
        <div className="py-16 text-center font-bold text-[#842E2E]">
          {error}
        </div>
      )}

      {/* รายการด่าน */}
      {!loading && !error && (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {challenges.map((c) => (
            <div
              key={c.id}
              className={`bg-[#31302E] text-[#F2F4F1] rounded-2xl p-6 flex flex-col gap-3 border border-transparent transition-all ${
                c.available
                  ? "hover:border-[#0B7A72] hover:-translate-y-0.5"
                  : "opacity-70"
              }`}
            >
              {/* หมวด + ความยาก */}
              <div className="flex items-center justify-between gap-2">
                <span
                  className={`text-[11px] font-bold px-2.5 py-1 rounded-md border border-black/20 ${categoryBadge(
                    c.category
                  )}`}
                >
                  {c.category}
                </span>
                <span className="inline-flex items-center gap-1 text-[11px] font-bold text-[#FFB020]">
                  <Zap className="w-3.5 h-3.5" />
                  {DIFF_LABEL[c.difficulty] ?? `ระดับ ${c.difficulty}`}
                </span>
              </div>

              {/* ชื่อด่าน */}
              <h3 className="text-xl font-bold leading-tight">{c.title}</h3>

              {/* คำอธิบาย */}
              <p className="text-sm font-bold text-[#F2F4F1]/80 leading-relaxed flex-1">
                {c.description}
              </p>

              {/* ปุ่มสถานะ */}
              {c.available ? (
                <button
                  type="button"
                  onClick={() => router.push(`/challenges/${c.id}/play`)}
                  className="mt-1 inline-flex items-center justify-center gap-2 bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-sm py-2.5 rounded-lg transition-colors cursor-pointer"
                >
                  <Target className="w-4 h-4" />
                  เริ่มเล่น
                </button>
              ) : (
                <div className="mt-1 inline-flex items-center justify-center gap-2 bg-[#1C1A16] text-[#F2F4F1]/50 font-bold text-sm py-2.5 rounded-lg">
                  <Lock className="w-4 h-4" />
                  เร็วๆ นี้
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* ไม่มีด่านเลย */}
      {!loading && !error && challenges.length === 0 && (
        <div className="py-16 text-center font-bold text-[#31302E]/70">
          ยังไม่มีด่านในระบบ
        </div>
      )}
    </div>
  );
}
