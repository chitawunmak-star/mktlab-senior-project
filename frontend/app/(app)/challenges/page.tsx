"use client";

import { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { ChevronDown } from "lucide-react";
import { apiChallenges, type ChallengeMeta } from "@/lib/api";
import ChallengeCard, { CATEGORY_CONFIG } from "@/components/ChallengeCard";
import Pagination, { paginate } from "@/components/Pagination";

const CATEGORY_LIST = ["SQL Injection", "XSS", "CSRF", "IDOR", "OS / Linux"];
const PER_PAGE = 6; // การ์ดด่านต่อหน้า

export default function ChallengesPage() {
  const router = useRouter();

  const [challenges, setChallenges] = useState<ChallengeMeta[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // State สำหรับค้นหาและกรองหมวดหมู่
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<string>("ALL");
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const gridTopRef = useRef<HTMLDivElement>(null);

  // หน้าปัจจุบัน — ผูกกับคำค้น/หมวด: เปลี่ยนการค้นหาเมื่อไหร่ กลับไปหน้า 1 เอง
  const filterKey = `${selectedCategory}|${searchQuery}`;
  const [pageState, setPageState] = useState({ key: filterKey, page: 1 });
  const page = pageState.key === filterKey ? pageState.page : 1;

  function goToPage(p: number) {
    setPageState({ key: filterKey, page: p });
    gridTopRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  // รองรับกรณีส่ง query ?category=... มาจากลิงก์อื่น
  useEffect(() => {
    // อ่าน ?category= จาก URL ฝั่ง client (ไม่ใช้ useSearchParams เพราะทำให้ build production ล้ม)
    const catParam = new URLSearchParams(window.location.search).get(
      "category",
    );
    if (catParam && CATEGORY_LIST.includes(catParam)) {
      setSelectedCategory(catParam);
    }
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

  // ดึงรายการด่านทั้งหมดจาก backend
  useEffect(() => {
    apiChallenges()
      .then((res) => setChallenges(res.challenges))
      .catch((err) =>
        setError(
          err instanceof Error ? err.message : "โหลดรายการด่านไม่สำเร็จ",
        ),
      )
      .finally(() => setLoading(false));
  }, []);

  // กรองด่านตามคำค้นหาและหมวดหมู่ที่เลือก (รองรับแม้มีหมวดใหม่ที่ Admin เพิ่มเข้ามา)
  // แสดงเฉพาะหมวดที่มีด่านอยู่จริง (ให้ตรงกับตัวเลข "หมวด" บนแดชบอร์ด) — เรียงตาม CATEGORY_LIST ก่อน แล้วตามด้วยหมวดอื่น
  const present = new Set(challenges.map((c) => c.category).filter(Boolean));
  const dynamicCategories = [
    ...CATEGORY_LIST.filter((c) => present.has(c)),
    ...Array.from(present).filter((c) => !CATEGORY_LIST.includes(c)),
  ];

  const filteredChallenges = challenges.filter((c) => {
    const matchCategory =
      selectedCategory === "ALL" || c.category === selectedCategory;
    const q = searchQuery.trim().toLowerCase();
    const matchSearch =
      !q ||
      c.title.toLowerCase().includes(q) ||
      c.description.toLowerCase().includes(q) ||
      c.category.toLowerCase().includes(q);
    return matchCategory && matchSearch;
  });

  const { pageItems, totalPages, current } = paginate(
    filteredChallenges,
    page,
    PER_PAGE,
  );

  return (
    <div className="relative flex-1 flex flex-col">
      {/* ================= ส่วนบน (พื้นหลังสีสว่าง #F2F4F1) ================= */}
      <div className="pb-8">
        <div className="mb-7">
          <div className="text-xs font-bold text-[#0B7A72] mb-0.5">
            root@mktlab:~$ ls challenges/
          </div>
          <h1 className="text-4xl md:text-5xl font-bold text-[#842E2E] tracking-tight">
            CHALLENGES
          </h1>
        </div>

        {/* แถบค้นหา + ปุ่ม Dropdown หมวดหมู่ */}
        <div className="flex flex-wrap items-center gap-4 md:gap-7">
          <div className="flex items-center bg-[#31302E] text-[#F2F4F1] rounded-full px-5 py-3 w-full max-w-[520px] shadow-sm">
            <span className="text-[#FFB020] font-bold text-xl mr-3 select-none">
              $
            </span>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder='ค้นหาด่าน เช่น "login", "ใบแจ้ง"..'
              className="w-full bg-transparent text-xs md:text-sm font-bold text-[#F2F4F1] placeholder:text-[#F2F4F1]/75 outline-none"
            />
          </div>

          <div className="relative" ref={dropdownRef}>
            <button
              type="button"
              onClick={() => setDropdownOpen((prev) => !prev)}
              className="inline-flex items-center justify-between gap-3 bg-[#31302E] text-[#F2F4F1] font-bold text-sm md:text-base px-6 py-2.5 rounded-full min-w-[125px] cursor-pointer shadow-sm transition-colors hover:bg-[#1C1A16]"
            >
              <span>{selectedCategory}</span>
              <ChevronDown
                className={`w-4 h-4 transition-transform ${
                  dropdownOpen ? "rotate-180" : ""
                }`}
              />
            </button>

            {dropdownOpen && (
              <div className="absolute left-0 mt-2 w-48 bg-[#BEBEBE] text-[#1C1A16] rounded-xl p-2 shadow-xl z-30 flex flex-col gap-1 border border-[#31302E]/20">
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
              </div>
            )}
          </div>
        </div>
      </div>

      {/* ================= ส่วนล่าง (พื้นหลังสีเข้ม #31302E เต็มจอ) ================= */}
      <div
        ref={gridTopRef}
        className="relative flex-1 w-screen left-1/2 -translate-x-1/2 bg-[#31302E] text-[#F2F4F1] -mb-8 py-10 scroll-mt-4"
      >
        <div className="max-w-[1180px] mx-auto px-6 lg:px-12">
          {loading && (
            <div className="py-20 text-center font-bold text-[#F2F4F1]">
              กำลังโหลดรายการด่าน...
            </div>
          )}

          {!loading && error && (
            <div className="py-20 text-center font-bold text-[#FFB020]">
              {error}
            </div>
          )}

          {/* เรียกใช้ Component <ChallengeCard /> */}
          {!loading && !error && filteredChallenges.length > 0 && (
            <>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8 max-w-[980px]">
                {pageItems.map((c) => (
                  <ChallengeCard
                    key={c.id}
                    challenge={c}
                    onStart={(id) => router.push(`/challenges/${id}/play`)}
                  />
                ))}
              </div>
              <div className="max-w-[980px]">
                <Pagination
                  page={current}
                  totalPages={totalPages}
                  onChange={goToPage}
                />
              </div>
            </>
          )}

          {!loading && !error && filteredChallenges.length === 0 && (
            <div className="py-20 text-center font-bold text-[#F2F4F1]/70">
              ไม่พบด่านที่ตรงกับการค้นหา
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
