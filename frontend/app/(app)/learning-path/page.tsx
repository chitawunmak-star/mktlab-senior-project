"use client";

import { useState, useEffect, useRef } from "react";
import { Loader2 } from "lucide-react";
import { apiLessons, type Lesson } from "@/lib/api";
import { SVG_ASSETS } from "@/lib/assets";
import Cardleaning from "@/components/LearningCard";
import { getLessonCover } from "@/lib/lessonCover";
import Pagination, { paginate } from "@/components/Pagination";

const PER_PAGE = 8; // การ์ดบทเรียนต่อหน้า (4 คอลัมน์ x 2 แถว)

export default function LearningPathPage() {
  const [lessons, setLessons] = useState<Lesson[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const gridTopRef = useRef<HTMLDivElement>(null);

  // หน้าปัจจุบัน — ผูกกับคำค้น: พิมพ์ค้นหาใหม่เมื่อไหร่ กลับไปหน้า 1 เอง
  const [pageState, setPageState] = useState({ key: searchQuery, page: 1 });
  const page = pageState.key === searchQuery ? pageState.page : 1;

  function goToPage(p: number) {
    setPageState({ key: searchQuery, page: p });
    gridTopRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  useEffect(() => {
    apiLessons()
      .then((res) => setLessons(res.lessons))
      .catch((err) =>
        setError(err instanceof Error ? err.message : "โหลดเอกสารไม่สำเร็จ"),
      )
      .finally(() => setLoading(false));
  }, []);

  const filteredLessons = lessons.filter(
    (l) =>
      l.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      l.category.toLowerCase().includes(searchQuery.toLowerCase()),
  );

  const { pageItems, totalPages, current } = paginate(
    filteredLessons,
    page,
    PER_PAGE,
  );

  return (
    <div className="relative flex-1 flex flex-col">
      {/* ================= ส่วนหัว (สีสว่าง #F2F4F1) ================= */}
      <div className="pb-4">
        <div className="mb-2">
          <div className="text-xs font-bold text-[#0B7A72] mb-0.5">
            root@mktlab:~$ cat lessons/
          </div>
          <h1 className="text-4xl md:text-5xl font-bold text-[#842E2E] tracking-tight uppercase">
            LEARNING PATH
          </h1>
        </div>
      </div>

      {/* ================= ส่วนรอยต่อ (รูปแฟ้ม SVG-learn) และกล่องค้นหา ================= */}
      <div className="relative w-screen left-1/2 -translate-x-1/2 h-[120px] md:h-[140px] mt-6 z-10">
        <img
          src={SVG_ASSETS.learningPathFolderBg}
          alt=""
          aria-hidden="true"
          className="absolute inset-0 w-full h-full object-cover object-top pointer-events-none select-none"
        />

        <div className="max-w-[1180px] mx-auto px-6 lg:px-12 h-full flex flex-col md:flex-row md:items-end justify-between relative z-10 pb-6">
          <h2 className="text-2xl md:text-3xl font-bold text-[#F2F4F1] tracking-wide flex items-center gap-3 pt-4 md:pt-0">
            คลังเอกสารจากแฟ้ม
            <span className="font-mono text-3xl md:text-4xl tracking-tighter text-[#FFB020]">
              MKTT1
            </span>
          </h2>

          <div className="flex items-center bg-[#1C1A16] text-[#F2F4F1] rounded-xl px-5 py-3 w-full max-w-[380px] shadow-sm md:mb-1">
            <span className="text-[#FFB020] font-bold text-xl mr-3 select-none">
              $
            </span>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder='ค้นหาบทเรียน เช่น "XSS", "OS"..'
              className="w-full bg-transparent text-xs md:text-sm font-bold text-[#F2F4F1] placeholder:text-[#F2F4F1]/60 outline-none"
            />
          </div>
        </div>
      </div>

      {/* ================= ส่วนคลังเอกสาร (สีเข้ม #31302E เต็มจอ) ================= */}
      <div className="relative flex-1 w-screen left-1/2 -translate-x-1/2 bg-[#31302E] text-[#F2F4F1] -mb-8 pb-20">
        {/* เส้นประคั่นยาวสุดขอบจอ (วางไว้นอก max-w-[1180px] เพื่อให้กางเต็ม w-screen) */}
        <div
          className="w-full h-[4px] mt-10 mb-14 opacity-95"
          style={{
            backgroundImage:
              "repeating-linear-gradient(to right, #F2F4F1 0 18px, transparent 18px 32px)",
          }}
        />

        <div
          ref={gridTopRef}
          className="max-w-[1180px] mx-auto px-6 lg:px-12 relative scroll-mt-6"
        >
          {/* Loading / Error States */}
          {loading && (
            <div className="flex items-center justify-center gap-3 py-20 text-[#F2F4F1] font-bold">
              <Loader2 className="w-6 h-6 animate-spin text-[#FFB020]" />
              กำลังเปิดแฟ้มเอกสาร...
            </div>
          )}
          {!loading && error && (
            <div className="py-20 text-center font-bold text-[#FFB020]">
              {error}
            </div>
          )}

          {/* Grid แสดงการ์ดบทเรียนผ่าน Component <Cardleaning /> */}
          {!loading && !error && filteredLessons.length > 0 && (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 lg:gap-9 max-w-[1080px] mx-auto">
                {pageItems.map((lesson) => (
                  <Cardleaning
                    key={lesson.id}
                    href={`/learning-path/${lesson.slug}`}
                    title={lesson.title}
                    cover={getLessonCover(lesson)}
                  />
                ))}
              </div>
              <Pagination
                page={current}
                totalPages={totalPages}
                onChange={goToPage}
              />
            </>
          )}

          {/* ถ้าค้นหาแล้วไม่เจอ */}
          {!loading && !error && filteredLessons.length === 0 && (
            <div className="py-20 text-center font-bold text-[#F2F4F1]/60">
              ไม่พบเอกสารในแฟ้ม
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
