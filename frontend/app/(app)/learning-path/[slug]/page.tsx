"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { Loader2, ArrowLeftToLine } from "lucide-react";
import { apiLessons, type Lesson } from "@/lib/api";
import { SVG_ASSETS } from "@/lib/assets";
import LessonContent from "@/components/LessonContent";

export default function LessonBlogPage() {
  const params = useParams();
  const slug = String(params.slug);
  const router = useRouter();

  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    // โหลดบทเรียนทั้งหมด แล้วหาอันที่ slug ตรงกับ URL
    apiLessons()
      .then((res) => {
        const found = res.lessons.find((l) => l.slug === slug);
        if (found) {
          setLesson(found);
        } else {
          setError("ไม่พบเอกสารนี้ในแฟ้มระบบ");
        }
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "โหลดเอกสารไม่สำเร็จ"),
      )
      .finally(() => setLoading(false));
  }, [slug]);

  if (loading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center font-bold text-[#31302E]">
        <Loader2 className="w-8 h-8 animate-spin text-[#0B7A72] mr-3" />
        กำลังดึงเอกสาร...
      </div>
    );
  }

  if (error || !lesson) {
    return (
      <div className="min-h-[60vh] flex flex-col items-center justify-center font-bold text-[#842E2E] gap-4">
        {error}
        <button
          onClick={() => router.push("/learning-path")}
          className="bg-[#31302E] text-[#F2F4F1] px-6 py-2 rounded-lg text-sm"
        >
          กลับไปคลังเอกสาร
        </button>
      </div>
    );
  }

  return (
    <div className="relative min-h-[calc(100vh-100px)] flex justify-center pb-20">
      {/* ================= พื้นหลัง SVG ลอยๆ (สไตล์หน้า Login) ================= */}
      <img
        src={SVG_ASSETS.loginBg}
        alt=""
        aria-hidden="true"
        className="pointer-events-none select-none fixed inset-0 w-full h-full object-cover opacity-60 z-0"
      />

      {/* ================= ตัวกระดาษ Blog (สไตล์ Medium) ================= */}
      <div className="relative z-10 w-full max-w-[840px] bg-[#31302E] text-[#F2F4F1] rounded-3xl p-8 md:p-14 shadow-2xl mt-4">
        {/* ปุ่มย้อนกลับ */}
        <button
          onClick={() => router.push("/learning-path")}
          className="inline-flex items-center text-[#BEBEBE] hover:text-[#FFB020] transition-colors cursor-pointer mb-8 gap-1"
        >
          <ArrowLeftToLine className="w-7 h-7" strokeWidth={1.5} />
          Back
        </button>

        {/* หัวข้อ Blog */}
        <h1 className="text-3xl md:text-5xl font-bold text-[#FFB020] leading-tight mb-8">
          {lesson.title}
        </h1>

        {/* รูปปก (ถ้ามี) - ตอนนี้ผมใส่รูป default ไว้ให้ก่อนตามภาพดีไซน์ */}
        <div className="w-full rounded-2xl overflow-hidden mb-10 bg-[#1C1A16]">
          <img
            src={SVG_ASSETS.challengeStoredXss}
            alt="Cover"
            className="w-full h-auto object-cover max-h-[300px]"
          />
        </div>

        {/* ================= เนื้อหา Blog (HTML จาก editor) ================= */}
        {lesson.body ? (
          <LessonContent html={lesson.body} />
        ) : (
          <div className="text-[#F2F4F1]/60 font-bold">
            บทเรียนนี้ยังไม่มีเนื้อหา
          </div>
        )}
      </div>
    </div>
  );
}
