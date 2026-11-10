"use client";

import { ChevronLeft, ChevronRight } from "lucide-react";

/** แบ่งรายการเป็นหน้าๆ — คืนรายการของหน้าปัจจุบัน + จำนวนหน้าทั้งหมด (หน้าเกินจะถูกปรับให้อยู่ในช่วง) */
export function paginate<T>(items: T[], page: number, perPage: number) {
  const totalPages = Math.max(1, Math.ceil(items.length / perPage));
  const current = Math.min(Math.max(1, page), totalPages);
  const start = (current - 1) * perPage;
  return { pageItems: items.slice(start, start + perPage), totalPages, current };
}

/**
 * Pagination — ปุ่มเลือกหน้า  ‹ 1 2 3 ›  (โทนเดียวกับพื้นเข้มของหน้า Challenges / Learning Path)
 *  - มีหน้าเดียว = ไม่แสดงอะไร
 *  - หน้าเยอะ จะย่อเป็น 1 … 4 5 6 … 10
 */
export default function Pagination({
  page,
  totalPages,
  onChange,
}: {
  page: number;
  totalPages: number;
  onChange: (page: number) => void;
}) {
  if (totalPages <= 1) return null;

  const pages: (number | "…")[] = [];
  for (let p = 1; p <= totalPages; p++) {
    if (p === 1 || p === totalPages || Math.abs(p - page) <= 1) pages.push(p);
    else if (pages[pages.length - 1] !== "…") pages.push("…");
  }

  const base =
    "min-w-10 h-10 px-3 inline-flex items-center justify-center rounded-xl text-sm font-bold transition-colors";
  const idle =
    "bg-[#1C1A16] text-[#F2F4F1] hover:bg-[#0B7A72] cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#FFB020]";

  return (
    <nav
      aria-label="เลือกหน้า"
      className="mt-12 flex flex-wrap items-center justify-center gap-2"
    >
      <button
        type="button"
        onClick={() => onChange(page - 1)}
        disabled={page <= 1}
        aria-label="หน้าก่อนหน้า"
        className={`${base} ${idle} disabled:opacity-30 disabled:cursor-not-allowed disabled:hover:bg-[#1C1A16]`}
      >
        <ChevronLeft className="w-4 h-4" />
      </button>

      {pages.map((p, i) =>
        p === "…" ? (
          <span key={`gap-${i}`} className="px-1 text-[#F2F4F1]/50 font-bold">
            …
          </span>
        ) : (
          <button
            key={p}
            type="button"
            onClick={() => onChange(p)}
            aria-label={`หน้า ${p}`}
            aria-current={p === page ? "page" : undefined}
            className={`${base} ${
              p === page ? "bg-[#FFB020] text-[#1C1A16] cursor-default" : idle
            }`}
          >
            {p}
          </button>
        ),
      )}

      <button
        type="button"
        onClick={() => onChange(page + 1)}
        disabled={page >= totalPages}
        aria-label="หน้าถัดไป"
        className={`${base} ${idle} disabled:opacity-30 disabled:cursor-not-allowed disabled:hover:bg-[#1C1A16]`}
      >
        <ChevronRight className="w-4 h-4" />
      </button>
    </nav>
  );
}
