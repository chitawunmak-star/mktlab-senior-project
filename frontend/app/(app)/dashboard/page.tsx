"use client";

import { useState } from "react";
import Link from "next/link";
import { Clock, Bookmark, Play } from "lucide-react";
import { CATEGORIES, CategoryName } from "@/lib/categories";
import { getSolvedCount, getFullyClearedCategoryCount } from "@/lib/challenges";
import { SVG_ASSETS } from "@/lib/assets";

const ALL_CATEGORIES = Object.keys(CATEGORIES) as CategoryName[];

const DASHBOARD_CHALLENGES = [
  {
    id: "stored-xss",
    title: "เว็บบอร์ด: StoredXSS",
    description: "ฝัง Script ผ่านช่องแสดงความคิดเห็น",
    image: SVG_ASSETS.challengeStoredXss,
    tab: "recent" as const,
  },
  {
    id: "login-bypass",
    title: "Login Bypass",
    description: "ฟอร์ม Login ที่ไม่ได้กรอง Input",
    image: SVG_ASSETS.challengeLoginBypass,
    tab: "recent" as const,
  },
];

export default function DashboardPage() {
  const [activeTab, setActiveTab] = useState<"recent" | "saved">("recent");
  const solvedCount = getSolvedCount();
  const clearedCategories = getFullyClearedCategoryCount(ALL_CATEGORIES);

  const displayedChallenges =
    activeTab === "recent"
      ? DASHBOARD_CHALLENGES
      : DASHBOARD_CHALLENGES.slice(0, 1);

  return (
    <div>
      {/* Header */}
      <div className="mb-4">
        <div className="text-xs font-bold text-[#0B7A72] mb-0.5">
          root@mktlab:~$ status
        </div>
        <h1 className="text-4xl md:text-5xl font-bold text-[#842E2E] tracking-tight">
          DASHBOARD
        </h1>
      </div>

      {/* Hero Banner */}
      <div className="bg-[#1C1A16] rounded-xl px-6 md:px-12 pt-6 pb-0 min-h-[150px] flex flex-col md:flex-row items-center justify-between gap-6 mb-8 overflow-hidden">
        <div className="w-44 md:w-56 shrink-0 self-end flex justify-center">
          <img
            src={SVG_ASSETS.dashboardBannerSpy}
            alt="Spy Character"
            className="w-full h-auto object-contain translate-y-1"
          />
        </div>

        <div className="flex-1 pb-6 md:pb-4 text-center md:text-left">
          <div className="text-3xl md:text-4xl font-bold text-[#F2F4F1]">
            Hi, <span className="text-[#FFB020]">NEWBIE01</span>
          </div>
          <div className="text-base md:text-lg font-bold text-[#F2F4F1] mt-2">
            Ready to heck?
          </div>
        </div>
      </div>

      {/* สรุปการใช้งานของคุณ */}
      <h2 className="text-lg font-bold text-[#31302E] mb-3">
        สรุปการใช้งานของคุณ
      </h2>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-9 max-w-[820px]">
        {/* Card 1 */}
        <div className="bg-[#31302E] text-[#F2F4F1] rounded-xl px-5 py-4">
          <div className="text-xs font-bold">ด่าน</div>
          <div className="text-2xl font-bold text-[#FFB020] my-1.5">
            {solvedCount || 10}
          </div>
          <div className="h-[2px] bg-[#F2F4F1] my-2" />
          <div className="text-xs font-bold">รวมทุกด่าน</div>
        </div>

        {/* Card 2 */}
        <div className="bg-[#31302E] text-[#F2F4F1] rounded-xl px-5 py-4">
          <div className="text-xs font-bold">หมวด</div>
          <div className="text-2xl font-bold text-[#FFB020] my-1.5">
            {clearedCategories}/{ALL_CATEGORIES.length}
          </div>
          <div className="h-[2px] bg-[#F2F4F1] my-2" />
          <div className="text-xs font-bold">
            {ALL_CATEGORIES.map((c) => CATEGORIES[c].short).join(",")}
          </div>
        </div>

        {/* Card 3 */}
        <div className="bg-[#31302E] text-[#F2F4F1] rounded-xl px-5 py-4">
          <div className="text-xs font-bold">ใช้งานล่าสุด</div>
          <div className="text-2xl font-bold text-[#FFB020] my-1.5">
            23/10/2026
          </div>
          <div className="h-[2px] bg-[#F2F4F1] my-2" />
          <div className="text-xs font-bold">เล่นต่อเนื่อง 0 วัน</div>
        </div>
      </div>

      {/* คลังด่าน */}
      <div className="bg-[#31302E] rounded-2xl overflow-hidden text-[#F2F4F1] max-w-[960px]">
        {/* แถบหัวข้อ + แท็บ ล่าสุด / บันทึก */}
        <div className="bg-[#1C1A16] px-6 md:px-8 pt-3.5 flex items-end justify-between">
          <h3 className="text-xl md:text-2xl font-bold pb-3.5">คลังด่าน</h3>

          <div className="flex items-end gap-1">
            <button
              type="button"
              onClick={() => setActiveTab("recent")}
              className={`inline-flex items-center gap-2 px-5 py-3 text-sm font-bold rounded-t-xl transition-colors cursor-pointer ${
                activeTab === "recent"
                  ? "bg-[#31302E] text-[#F2F4F1]"
                  : "text-[#F2F4F1]/75 hover:text-[#F2F4F1]"
              }`}
            >
              <Clock className="w-4 h-4" />
              ล่าสุด
            </button>

            <button
              type="button"
              onClick={() => setActiveTab("saved")}
              className={`inline-flex items-center gap-2 px-5 py-3 text-sm font-bold rounded-t-xl transition-colors cursor-pointer ${
                activeTab === "saved"
                  ? "bg-[#31302E] text-[#F2F4F1]"
                  : "text-[#F2F4F1]/75 hover:text-[#F2F4F1]"
              }`}
            >
              <Bookmark className="w-4 h-4" />
              บันทึก
            </button>
          </div>
        </div>

        {/* รายการด่าน (ชี้เมาส์แล้วพื้นหลังเป็น #1C1A16 พร้อมปุ่ม Play สี #0B7A72) */}
        <div className="p-6 md:p-8 flex flex-col gap-3">
          {displayedChallenges.map((item) => (
            <Link
              key={item.id}
              href={`/challenges`}
              className="group flex items-center justify-between gap-4 p-4 rounded-xl transition-all hover:bg-[#1C1A16]"
            >
              <div className="flex items-center gap-5">
                <div className="w-20 h-20 rounded-xl overflow-hidden shrink-0 bg-[#1C1A16] flex items-center justify-center">
                  <img
                    src={item.image}
                    alt={item.title}
                    className="w-full h-full object-cover"
                  />
                </div>
                <div>
                  <h4 className="text-xl md:text-2xl font-bold text-[#F2F4F1]">
                    {item.title}
                  </h4>
                  <p className="text-sm font-bold text-[#F2F4F1]/90 mt-1">
                    {item.description}
                  </p>
                </div>
              </div>

              {/* ปุ่ม Play โผล่เมื่อเอาเมาส์ชี้ */}
              <div className="w-12 h-12 rounded-full bg-[#0B7A72] text-[#F2F4F1] flex items-center justify-center shrink-0 opacity-0 group-hover:opacity-100 transition-opacity shadow-md">
                <Play className="w-5 h-5 translate-x-0.5" />
              </div>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
