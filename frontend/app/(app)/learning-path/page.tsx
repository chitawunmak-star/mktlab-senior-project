"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import {
  GraduationCap,
  Database,
  TerminalSquare,
  Code2,
  Files,
  BookOpen,
  ChevronDown,
  Target,
  Lightbulb,
  Wrench,
  ShieldCheck,
  Play,
  Loader2,
  type LucideIcon,
} from "lucide-react";
import { apiLessons, type Lesson } from "@/lib/api";

// หมวด -> สี badge (มี fallback ถ้าหมวดใหม่ที่ admin เพิ่มเอง)
const CAT_BADGE: Record<string, string> = {
  "เริ่มที่นี่": "bg-[#0B7A72] text-[#F2F4F1]",
  "SQL Injection": "bg-[#842E2E] text-[#F2F4F1]",
  "OS / Linux": "bg-[#1C1A16] text-[#F2F4F1]",
  XSS: "bg-[#FFB020] text-[#1C1A16]",
  CSRF: "bg-[#A9761A] text-[#F2F4F1]",
  IDOR: "bg-[#0B7A72] text-[#F2F4F1]",
};
function badgeFor(cat: string): string {
  return CAT_BADGE[cat] ?? "bg-[#31302E] text-[#F2F4F1]";
}

// หมวด -> ไอคอน
const CAT_ICON: Record<string, LucideIcon> = {
  "เริ่มที่นี่": GraduationCap,
  "SQL Injection": Database,
  "OS / Linux": TerminalSquare,
  XSS: Code2,
  IDOR: Files,
};
function iconFor(cat: string): LucideIcon {
  return CAT_ICON[cat] ?? BookOpen;
}

function Section({
  icon: Icon,
  title,
  color,
  children,
}: {
  icon: LucideIcon;
  title: string;
  color: string;
  children: React.ReactNode;
}) {
  return (
    <div className="mb-4">
      <div className={`flex items-center gap-2 font-bold text-sm mb-1.5 ${color}`}>
        <Icon className="w-4 h-4" />
        {title}
      </div>
      <div className="text-sm text-[#F2F4F1]/90 leading-relaxed">{children}</div>
    </div>
  );
}

export default function LearningPathPage() {
  const [lessons, setLessons] = useState<Lesson[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [openSlug, setOpenSlug] = useState<string | null>(null);

  useEffect(() => {
    apiLessons()
      .then((res) => {
        setLessons(res.lessons);
        // เปิดบทแรกไว้ให้เลย
        if (res.lessons.length > 0) setOpenSlug(res.lessons[0].slug);
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "โหลดบทเรียนไม่สำเร็จ")
      )
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      {/* Header */}
      <div className="mb-4">
        <div className="text-xs font-bold text-[#0B7A72] mb-0.5">
          root@mktlab:~$ cat lessons/
        </div>
        <h1 className="text-4xl md:text-5xl font-bold text-[#842E2E] tracking-tight">
          LEARNING PATH
        </h1>
      </div>

      <p className="text-[#31302E] font-bold mb-6 max-w-[760px]">
        อ่านบทเรียนพวกนี้ก่อนลงมือทำ lab ได้เลย — อธิบายแบบบ้านๆ
        คนไม่มีพื้นฐานก็เข้าใจ ว่าแต่ละช่องโหว่คืออะไร เกิดได้ยังไง
        และลงมือทำยังไง กดที่หัวข้อเพื่อเปิดอ่าน 👇
      </p>

      {loading && (
        <div className="flex items-center gap-2 py-16 justify-center text-[#31302E] font-bold">
          <Loader2 className="w-5 h-5 animate-spin" />
          กำลังโหลดบทเรียน...
        </div>
      )}
      {!loading && error && (
        <div className="py-16 text-center font-bold text-[#842E2E]">{error}</div>
      )}
      {!loading && !error && lessons.length === 0 && (
        <div className="py-16 text-center font-bold text-[#31302E]/70">
          ยังไม่มีบทเรียน
        </div>
      )}

      <div className="flex flex-col gap-3 max-w-[820px]">
        {lessons.map((lesson) => {
          const Icon = iconFor(lesson.category);
          const open = openSlug === lesson.slug;
          return (
            <div
              key={lesson.slug}
              className="bg-[#31302E] text-[#F2F4F1] rounded-2xl overflow-hidden"
            >
              {/* หัวข้อ (กดเปิด-ปิด) */}
              <button
                type="button"
                onClick={() => setOpenSlug(open ? null : lesson.slug)}
                className="w-full flex items-center gap-4 p-5 text-left cursor-pointer hover:bg-[#3a3936] transition-colors"
              >
                <div className="w-11 h-11 rounded-xl bg-[#1C1A16] flex items-center justify-center shrink-0">
                  <Icon className="w-5 h-5 text-[#FFB020]" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap mb-1">
                    <span
                      className={`text-[11px] font-bold px-2 py-0.5 rounded-md ${badgeFor(
                        lesson.category
                      )}`}
                    >
                      {lesson.category}
                    </span>
                    {lesson.difficulty && (
                      <span className="text-[11px] font-bold text-[#FFB020]">
                        {lesson.difficulty}
                      </span>
                    )}
                  </div>
                  <h3 className="text-lg font-bold leading-tight">
                    {lesson.title}
                  </h3>
                </div>
                <ChevronDown
                  className={`w-5 h-5 shrink-0 transition-transform ${
                    open ? "rotate-180" : ""
                  }`}
                />
              </button>

              {/* เนื้อหา */}
              {open && (
                <div className="px-5 pb-5 pt-1 border-t border-[#1C1A16]">
                  <div className="pt-4">
                    {lesson.what && (
                      <Section icon={Target} title="มันคืออะไร" color="text-[#FFB020]">
                        {lesson.what}
                      </Section>
                    )}

                    {lesson.why && (
                      <Section
                        icon={Lightbulb}
                        title="ทำไมถึงเกิดช่องโหว่นี้"
                        color="text-[#FFB020]"
                      >
                        {lesson.why}
                      </Section>
                    )}

                    {lesson.how.length > 0 && (
                      <Section
                        icon={Wrench}
                        title={lesson.challenge_id ? "วิธีลงมือทำ" : "ทำยังไง"}
                        color="text-[#FFB020]"
                      >
                        <ol className="list-decimal list-inside space-y-1">
                          {lesson.how.map((step, i) => (
                            <li key={i}>{step}</li>
                          ))}
                        </ol>
                      </Section>
                    )}

                    {lesson.payload && (
                      <div className="mb-4">
                        <div className="text-xs font-bold text-[#F2F4F1]/60 mb-1.5">
                          ตัวอย่าง
                        </div>
                        <pre className="bg-[#1C1A16] text-[#4ADE80] rounded-xl p-4 text-xs font-mono overflow-x-auto whitespace-pre-wrap">
                          {lesson.payload}
                        </pre>
                      </div>
                    )}

                    {lesson.defend && (
                      <Section
                        icon={ShieldCheck}
                        title="ป้องกันยังไง"
                        color="text-[#0B7A72]"
                      >
                        {lesson.defend}
                      </Section>
                    )}

                    <Link
                      href={
                        lesson.challenge_id
                          ? `/challenges/${lesson.challenge_id}/play`
                          : "/challenges"
                      }
                      className="inline-flex items-center gap-2 bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-sm py-2.5 px-5 rounded-lg transition-colors mt-1"
                    >
                      <Play className="w-4 h-4" />
                      {lesson.challenge_id ? "ไปลองทำ Lab" : "ดูด่านทั้งหมด"}
                    </Link>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
