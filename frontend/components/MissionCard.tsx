"use client";

import { useEffect, useState } from "react";
import {
  ChevronDown,
  ChevronUp,
  ClipboardList,
  Compass,
  Flag,
  Lightbulb,
  Target,
  Wrench,
} from "lucide-react";
import { apiChallenges, type ChallengeMeta, type Mission } from "@/lib/api";

const ROWS: { key: keyof Mission; label: string; icon: typeof Target }[] = [
  { key: "goal", label: "เป้าหมาย", icon: Target },
  { key: "start", label: "เริ่มจาก", icon: Compass },
  { key: "flag", label: "Flag อยู่ที่", icon: Flag },
  { key: "tools", label: "เครื่องมือ", icon: Wrench },
];

const COLLAPSE_KEY = "mktlab_mission_collapsed"; // จำว่าผู้เล่นย่อการ์ดของด่านไหนไว้

function readCollapsed(): Record<string, boolean> {
  try {
    return JSON.parse(localStorage.getItem(COLLAPSE_KEY) || "{}");
  } catch {
    return {};
  }
}

/**
 * MissionCard — การ์ด "วิธีเล่นด่านนี้" อยู่เหนือกล่อง lab
 *  - บอก เป้าหมาย / เริ่มจากตรงไหน / flag อยู่ที่ไหน / ใช้เครื่องมืออะไร
 *  - ข้อมูลมาจาก DB (แอดมินแก้ได้ในหน้า Admin) ถ้ายังไม่ได้เขียน -> ใช้คำอธิบายด่านแทน
 *  - กดย่อ/ขยายได้ และจำสถานะไว้ต่อด่าน
 */
export default function MissionCard({ challengeId }: { challengeId: string }) {
  const [meta, setMeta] = useState<ChallengeMeta | null>(null);
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    let alive = true;
    apiChallenges()
      .then((r) => {
        if (!alive) return;
        setMeta(r.challenges.find((c) => c.id === challengeId) ?? null);
        setCollapsed(!!readCollapsed()[challengeId]);
      })
      .catch(() => {
        /* โหลดไม่ได้ก็ไม่แสดงการ์ด — ไม่บล็อกการเล่น */
      });
    return () => {
      alive = false;
    };
  }, [challengeId]);

  function toggle() {
    const next = !collapsed;
    setCollapsed(next);
    try {
      const all = readCollapsed();
      if (next) all[challengeId] = true;
      else delete all[challengeId];
      localStorage.setItem(COLLAPSE_KEY, JSON.stringify(all));
    } catch {
      /* เบราว์เซอร์ปิด localStorage — แค่ไม่จำสถานะ */
    }
  }

  if (!meta) return null;
  const mission = meta.mission;
  const rows = mission ? ROWS.filter((r) => mission[r.key]) : [];
  if (rows.length === 0 && !meta.description) return null;

  return (
    <section className="bg-[#31302E] text-[#F2F4F1] rounded-2xl mb-6 border-l-4 border-[#FFB020] overflow-hidden">
      <button
        type="button"
        onClick={toggle}
        aria-expanded={!collapsed}
        className="w-full flex items-center justify-between gap-3 px-6 py-4 text-left cursor-pointer hover:bg-[#1C1A16]/30 transition-colors"
      >
        <span className="flex items-center gap-2 min-w-0">
          <ClipboardList className="w-5 h-5 text-[#FFB020] shrink-0" />
          <span className="text-lg font-bold whitespace-nowrap">วิธีเล่นด่านนี้</span>
          <span className="text-sm text-[#F2F4F1]/60 truncate">· {meta.title}</span>
        </span>
        <span className="flex items-center gap-1 text-xs font-bold text-[#F2F4F1]/70 shrink-0">
          {collapsed ? "ดู" : "ย่อ"}
          {collapsed ? (
            <ChevronDown className="w-4 h-4" />
          ) : (
            <ChevronUp className="w-4 h-4" />
          )}
        </span>
      </button>

      {!collapsed && (
        <div className="px-6 pb-5">
          {rows.length > 0 ? (
            <dl className="grid gap-3">
              {rows.map(({ key, label, icon: Icon }) => (
                <div
                  key={key}
                  className="grid grid-cols-[auto_1fr] sm:grid-cols-[140px_1fr] gap-x-3 gap-y-1 items-start"
                >
                  <dt className="flex items-center gap-2 text-sm font-bold text-[#FFB020]">
                    <Icon className="w-4 h-4 shrink-0" />
                    {label}
                  </dt>
                  <dd className="text-sm leading-relaxed text-[#F2F4F1]/90 col-span-2 sm:col-span-1">
                    {mission![key]}
                  </dd>
                </div>
              ))}
            </dl>
          ) : (
            <p className="text-sm leading-relaxed text-[#F2F4F1]/90">
              {meta.description}
            </p>
          )}

          <div className="mt-4 pt-3 border-t border-[#F2F4F1]/10 text-xs text-[#F2F4F1]/60 flex flex-wrap items-center gap-x-2 gap-y-1">
            <span>
              Flag มีรูปแบบ <code className="text-[#FFB020]">FLAG&#123;...&#125;</code>{" "}
              — เจอแล้วส่งในช่อง &quot;ส่ง Flag&quot; ด้านล่าง
            </span>
            <span aria-hidden>·</span>
            <span className="inline-flex items-center gap-1">
              ติดตรงไหนกด <Lightbulb className="w-3.5 h-3.5 text-[#FFB020]" /> คำใบ้
              (หักครั้งละ 10 แต้ม)
            </span>
          </div>
        </div>
      )}
    </section>
  );
}
