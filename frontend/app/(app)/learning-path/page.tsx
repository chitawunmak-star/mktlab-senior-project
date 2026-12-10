"use client";

import { useState, useEffect, useRef } from "react";
import { Loader2, ChevronDown } from "lucide-react";
import { apiLessons, type Lesson } from "@/lib/api";
import { SVG_ASSETS } from "@/lib/assets";
import Cardleaning from "@/components/LearningCard";
import { getLessonCover } from "@/lib/lessonCover";
import Pagination, { paginate } from "@/components/Pagination";
import { CATEGORY_CONFIG } from "@/components/ChallengeCard";

// หมวดหลัก (มีสีประจำใน CATEGORY_CONFIG) — ให้ตรงกับหน้า Challenges
const CATEGORY_LIST = ["SQL Injection", "XSS", "CSRF", "IDOR", "OS / Linux"];
const PER_PAGE = 8; // การ์ดบทเรียนต่อหน้า (4 คอลัมน์ x 2 แถว)

export default function LearningPathPage() {
  const [lessons, setLessons] = useState<Lesson[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [searchQuery, setSearchQuery] = useState("");

  // ตัวกรองหมวดหมู่ (เหมือนหน้า Challenges)
  const [selectedCategory, setSelectedCategory] = useState<string>("ALL");
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const gridTopRef = useRef<HTMLDivElement>(null);

  // หน้าปัจจุบัน — ผูกกับคำค้น+หมวด: เปลี่ยนตัวกรองเมื่อไหร่ กลับไปหน้า 1 เอง
  const filterKey = `${selectedCategory}|${searchQuery}`;
  const [pageState, setPageState] = useState({ key: filterKey, page: 1 });
  const page = pageState.key === filterKey ? pageState.page : 1;

  function goToPage(p: number) {
    setPageState({ key: filterKey, page: p });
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

  // ปิด Dropdown เมื่อคลิกนอกกล่อง
  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(e.target as Node)
      ) {
        setDropdownOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // แสดงเฉพาะหมวดที่มีบทเรียนอยู่จริง — เรียงตาม CATEGORY_LIST ก่อน แล้วตามด้วยหมวดอื่น
  const present = new Set(lessons.map((l) => l.category).filter(Boolean));
  const dynamicCategories = [
    ...CATEGORY_LIST.filter((c) => present.has(c)),
    ...Array.from(present).filter((c) => !CATEGORY_LIST.includes(c)),
  ];

  const filteredLessons = lessons.filter((l) => {
    const matchCategory =
      selectedCategory === "ALL" || l.category === selectedCategory;
    const q = searchQuery.trim().toLowerCase();
    const matchSearch =
      !q ||
      l.title.toLowerCase().includes(q) ||
      l.category.toLowerCase().includes(q);
    return matchCategory && matchSearch;
  });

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

          {/* กล่องค้นหา + Dropdown หมวดหมู่ */}
          <div className="flex items-center gap-3 w-full md:w-auto md:mb-1">
            <div className="flex items-center bg-[#1C1A16] text-[#F2F4F1] rounded-xl px-5 py-3 w-full max-w-[380px] shadow-sm">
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

            <div className="relative shrink-0" ref={dropdownRef}>
              <button
                type="button"
                onClick={() => setDropdownOpen((prev) => !prev)}
                className="inline-flex items-center justify-between gap-2 bg-[#1C1A16] text-[#F2F4F1] font-bold text-xs md:text-sm px-4 py-3 rounded-xl min-w-[110px] cursor-pointer shadow-sm transition-colors hover:bg-[#31302E]"
              >
                <span className="truncate max-w-[120px]">
                  {selectedCategory}
                </span>
                <ChevronDown
                  className={`w-4 h-4 shrink-0 transition-transform ${
                    dropdownOpen ? "rotate-180" : ""
                  }`}
                />
              </button>

              {dropdownOpen && (
                <div className="absolute right-0 mt-2 w-48 bg-[#BEBEBE] text-[#1C1A16] rounded-xl p-2 shadow-xl z-30 flex flex-col gap-1 border border-[#31302E]/20">
                  {selectedCategory !== "ALL" && (
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedCategory("ALL");
                        setDropdownOpen(false);
                      }}
                      className="w-full text-left px-3.5 py-2 rounded-lg text-xs font-bold transition-colors hover:bg-[#31302E] hover:text-[#F2F4F1] cursor-pointer"
                    >
                      ALL
                    </button>
                  )}

                  {dynamicCategories.map((cat) => {
                    const isSelected = selectedCategory === cat;
                    const hoverClass =
                      CATEGORY_CONFIG[cat]?.hoverBg ??
                      "hover:bg-[#31302E] hover:text-[#F2F4F1]";
                    const activeClass = isSelected
                      ? (CATEGORY_CONFIG[cat]?.badgeBg ??
                        "bg-[#31302E] text-[#F2F4F1]")
                      : "text-[#1C1A16]";

                    return (
                      <button
                        key={cat}
                        type="button"
                        onClick={() => {
                          setSelectedCategory(cat);
                          setDropdownOpen(false);
                        }}
                        className={`w-full text-left px-3.5 py-2 rounded-lg text-xs font-bold transition-colors cursor-pointer ${activeClass} ${hoverClass}`}
                      >
                        {cat}
                      </button>
                    );
                  })}

                  {dynamicCategories.length === 0 && (
                    <div className="px-3.5 py-2 text-xs font-bold text-[#1C1A16]/50">
                      ยังไม่มีหมวด
                    </div>
                  )}
                </div>
              )}
            </div>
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
