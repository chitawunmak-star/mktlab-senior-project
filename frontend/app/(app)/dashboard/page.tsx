"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Clock, Bookmark, Play, Trophy } from "lucide-react";
import { SVG_ASSETS } from "@/lib/assets";
import { apiDashboard, isLoggedIn, type DashboardData } from "@/lib/api";
import { resolveChallengeImage } from "@/lib/cardImages";

// เลือกรูปปกด่านจาก "หมวด" (ตอนนี้มีรูปจริง 2 แบบ ใช้เป็นค่าเริ่มต้นไปก่อน)
function imageForCategory(category: string): string {
  if (category === "XSS") return SVG_ASSETS.challengeStoredXss;
  return SVG_ASSETS.challengeLoginBypass;
}

// แปลงวันที่จาก backend ("2026-10-16") เป็นแบบไทย ("16/10/2026")
function formatDate(iso: string | null): string {
  if (!iso) return "—";
  const [y, m, d] = iso.split("-");
  if (!y || !m || !d) return iso;
  return `${d}/${m}/${y}`;
}

export default function DashboardPage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<"recent" | "saved">("recent");

  // ข้อมูลจริงจาก backend (null = ยังไม่โหลดเสร็จ)
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // ตอนเปิดหน้า: ถ้ายังไม่ login เด้งไป /login, ถ้า login แล้วดึงข้อมูล dashboard
  useEffect(() => {
    if (!isLoggedIn()) {
      router.replace("/login");
      return;
    }
    apiDashboard()
      .then(setData)
      .catch((err) =>
        setError(err instanceof Error ? err.message : "โหลดข้อมูลไม่สำเร็จ"),
      )
      .finally(() => setLoading(false));
  }, [router]);

  // ---- สถานะ: กำลังโหลด ----
  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center py-20 text-[#31302E] font-bold">
        กำลังโหลดข้อมูล...
      </div>
    );
  }

  // ---- สถานะ: โหลดพลาด (เช่น token หมดอายุ / backend ไม่เปิด) ----
  if (error || !data) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center py-20 gap-3">
        <div className="text-[#842E2E] font-bold">{error || "ไม่พบข้อมูล"}</div>
        <Link
          href="/login"
          className="bg-[#0B7A72] text-[#F2F4F1] font-bold text-sm py-2 px-6 rounded-md"
        >
          กลับไปหน้าเข้าสู่ระบบ
        </Link>
      </div>
    );
  }

  // ---- มีข้อมูลแล้ว: เตรียมค่าไปแสดง ----
  const { user, stats } = data;

  // แปลงรายการด่านล่าสุดจาก backend ให้พร้อมแสดง (ใส่รูปปกตามหมวด)
  const recentChallenges = data.recent_challenges.map((c) => ({
    id: c.id,
    title: c.title,
    description: c.description,
    image: resolveChallengeImage(c),
  }));

  // แท็บ "บันทึก" ยังไม่มีระบบ bookmark -> ว่างไว้ก่อน
  const displayedChallenges = activeTab === "recent" ? recentChallenges : [];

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
            Hi,{" "}
            <span className="text-[#FFB020] uppercase">
              {user.display_name || user.username}
            </span>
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

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-9 max-w-[1040px]">
        {/* Card 0 — คะแนนรวม (เด่นสุด) */}
        <div className="bg-[#0B7A72] text-[#F2F4F1] rounded-xl px-5 py-4">
          <div className="text-xs font-bold flex items-center gap-1.5">
            <Trophy className="w-3.5 h-3.5" />
            คะแนนรวม
          </div>
          <div className="text-2xl font-bold text-[#FFB020] my-1.5">
            {stats.total_score ?? 0}
          </div>
          <div className="h-[2px] bg-[#F2F4F1] my-2" />
          <div className="text-xs font-bold">แต้มสะสมจากทุกด่าน</div>
        </div>

        {/* Card 1 — ด่านที่ผ่านทั้งหมด */}
        <div className="bg-[#31302E] text-[#F2F4F1] rounded-xl px-5 py-4">
          <div className="text-xs font-bold">ด่าน</div>
          <div className="text-2xl font-bold text-[#FFB020] my-1.5">
            {stats.solved_count}
          </div>
          <div className="h-[2px] bg-[#F2F4F1] my-2" />
          <div className="text-xs font-bold">รวมทุกด่าน</div>
        </div>

        {/* Card 2 — หมวดที่เคลียร์ครบ */}
        <div className="bg-[#31302E] text-[#F2F4F1] rounded-xl px-5 py-4">
          <div className="text-xs font-bold">หมวด</div>
          <div className="text-2xl font-bold text-[#FFB020] my-1.5">
            {stats.categories_cleared}/{stats.categories_total}
          </div>
          <div className="h-[2px] bg-[#F2F4F1] my-2" />
          <div className="text-xs font-bold">เคลียร์ครบทุกด่านในหมวด</div>
        </div>

        {/* Card 3 — ใช้งานล่าสุด + streak */}
        <div className="bg-[#31302E] text-[#F2F4F1] rounded-xl px-5 py-4">
          <div className="text-xs font-bold">ใช้งานล่าสุด</div>
          <div className="text-2xl font-bold text-[#FFB020] my-1.5">
            {formatDate(stats.last_active)}
          </div>
          <div className="h-[2px] bg-[#F2F4F1] my-2" />
          <div className="text-xs font-bold">
            เล่นต่อเนื่อง {stats.streak_days} วัน
          </div>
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

        {/* รายการด่าน */}
        <div className="p-6 md:p-8 flex flex-col gap-3">
          {displayedChallenges.length === 0 ? (
            // ว่าง: แท็บบันทึกยังไม่มีระบบ หรือยังไม่เคยผ่านด่าน
            <div className="text-sm font-bold text-[#F2F4F1]/70 py-6 text-center">
              {activeTab === "saved"
                ? "ยังไม่มีด่านที่บันทึกไว้"
                : "ยังไม่เคยผ่านด่าน — ไปลองเล่นกันเลย!"}
            </div>
          ) : (
            displayedChallenges.map((item) => (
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
            ))
          )}
        </div>
      </div>
    </div>
  );
}
