"use client";

import { Lightbulb, Loader2, X } from "lucide-react";
import type { HintState } from "@/lib/api";

interface HintPanelProps {
  state: HintState; // total / used / cost / revealed (คำใบ้ที่ปลดล็อกแล้วทุกขั้น)
  busy: boolean; // กำลังขอคำใบ้อยู่ (กันกดซ้ำ)
  error: string; // ข้อความ error ตอนขอคำใบ้ (ว่าง = ไม่มี)
  onRequest: () => void; // กดปุ่มขอคำใบ้ขั้นถัดไป
  onClose: () => void; // กด X
}

// ขนาดตาม Figma (การ์ดกว้าง 240px): กล่องคำใบ้หนึ่งช่องสูง 52px ห่างกัน 14px
const SLOT_H = 52;
const SLOT_GAP = 14;

export default function HintPanel({
  state,
  busy,
  error,
  onRequest,
  onClose,
}: HintPanelProps) {
  const { total, used, cost, revealed } = state;
  const started = revealed.length > 0;
  const allUsed = used >= total;

  // จองพื้นที่ไว้ให้ครบทุกช่อง การ์ดจะได้ไม่สูงขึ้นทีละขั้นตอนขอคำใบ้
  // (ใช้เฉพาะจอกว้างที่การ์ดแคบอยู่ข้างกล่องแล็บ — จอแคบที่การ์ดกว้างเต็มแถวไม่ต้องจอง)
  const reservedH = total * SLOT_H + (total - 1) * SLOT_GAP;

  return (
    <section
      aria-label="คำใบ้"
      className="w-full rounded-2xl border border-[#FFB020]/30 bg-[#1C1A16] p-3 text-left text-[#F2F4F1] shadow-2xl"
    >
      {/* หัวการ์ด: ไอคอน + คำใบ้ ใช้แล้ว/ทั้งหมด + ปุ่มปิด */}
      <div className="flex items-center justify-between gap-2">
        <h2 className="flex items-center gap-1.5 text-sm font-bold text-[#FFB020]">
          <Lightbulb className="h-3.5 w-3.5" aria-hidden="true" />
          คำใบ้ {used}/{total}
        </h2>
        <button
          type="button"
          onClick={onClose}
          aria-label="ปิดคำใบ้"
          className="cursor-pointer text-[#F2F4F1]/50 transition-colors hover:text-[#F2F4F1]"
        >
          <X className="h-3.5 w-3.5" aria-hidden="true" />
        </button>
      </div>

      {/* ยังไม่เคยขอ: ข้อความบอกวิธี / ขอแล้ว: การ์ดคำใบ้เรียงทุกขั้น */}
      {started ? (
        <ol
          aria-live="polite"
          className="mt-3 flex flex-col min-[1250px]:min-h-[var(--reserved-h)]"
          style={
            {
              gap: SLOT_GAP,
              "--reserved-h": `${reservedH}px`,
            } as React.CSSProperties
          }
        >
          {revealed.map((text, i) => (
            <li
              key={i}
              className="rounded-lg bg-[#31302E] px-3 py-2.5 text-sm font-bold leading-relaxed text-[#F2F4F1]"
              style={{ minHeight: SLOT_H }}
            >
              {text}
            </li>
          ))}
        </ol>
      ) : (
        <p className="mt-3 text-[11px] font-bold text-[#F2F4F1]/50">
          กดปุ่มด้านล่างเพื่อขอคำใบ้ขั้นแรก (เสีย {cost} แต้ม)
        </p>
      )}

      {error && (
        <div className="mt-3 text-[11px] font-bold text-[#FFB020]">{error}</div>
      )}

      {/* ท้ายการ์ด: ปุ่มขอคำใบ้ / ข้อความเมื่อขอครบแล้ว */}
      <div className="mt-3.5">
        {allUsed ? (
          <div className="py-1.5 text-center text-[11px] font-bold text-[#F2F4F1]/50">
            ขอคำใบ้ครบทุกขั้นแล้ว (-{used * cost} แต้ม)
          </div>
        ) : (
          <button
            type="button"
            onClick={onRequest}
            disabled={busy}
            className="inline-flex w-full cursor-pointer items-center justify-center gap-2 rounded-lg bg-[#31302E] px-3 py-2 text-sm font-bold text-[#F2F4F1] transition-colors hover:bg-[#FFB020] hover:text-[#1C1A16] disabled:cursor-not-allowed disabled:opacity-60"
          >
            {busy ? (
              <Loader2
                className="h-3.5 w-3.5 animate-spin"
                aria-hidden="true"
              />
            ) : (
              <Lightbulb className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            ขอคำใบ้ (-{cost} แต้ม)
          </button>
        )}
      </div>
    </section>
  );
}
