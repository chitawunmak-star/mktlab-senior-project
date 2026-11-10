"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Target,
  BookOpen,
  BookMarked,
  User,
  Shield,
  FileText,
  Flag,
  type LucideIcon,
} from "lucide-react";
import { apiLessons } from "@/lib/api";

type CrumbItem = {
  label: string;
  href?: string;
  icon: LucideIcon;
};

// แผนที่เส้นทางหลักของเว็บคู่กับชื่อและไอคอน (ไม่มีหน้าแรก Home แล้ว)
const MAIN_ROUTES: Record<string, { label: string; icon: LucideIcon }> = {
  dashboard: { label: "Dashboard", icon: LayoutDashboard },
  challenges: { label: "Challenges", icon: Target },
  "learning-path": { label: "Learning Path", icon: BookOpen },
  handbook: { label: "Handbook", icon: BookMarked },
  profile: { label: "Profile", icon: User },
  admin: { label: "Admin", icon: Shield },
};

export default function Breadcrumbs() {
  const pathname = usePathname();
  const [lessonTitle, setLessonTitle] = useState<string | null>(null);

  // แยก URL ออกเป็นส่วนๆ เช่น "/learning-path/sqli" -> ["learning-path", "sqli"]
  const segments = pathname.split("/").filter(Boolean);
  const firstSegment = segments[0];
  const secondSegment = segments[1];

  // ถ้าอยู่ในหน้าอ่านบทเรียน (/learning-path/[slug]) ให้ดึงชื่อบทเรียนจริงมาแสดง
  useEffect(() => {
    if (firstSegment === "learning-path" && secondSegment) {
      apiLessons()
        .then((res) => {
          const found = res.lessons.find((l) => l.slug === secondSegment);
          setLessonTitle(found ? found.title : secondSegment);
        })
        .catch(() => setLessonTitle(secondSegment));
    } else {
      setLessonTitle(null);
    }
  }, [firstSegment, secondSegment]);

  const crumbs: CrumbItem[] = [];

  // ชั้นที่ 1: หมวดหลัก (Dashboard, Challenges, Learning Path, ฯลฯ)
  if (firstSegment && MAIN_ROUTES[firstSegment]) {
    const mainRoute = MAIN_ROUTES[firstSegment];
    crumbs.push({
      label: mainRoute.label,
      // ถ้าอยู่ในหน้าย่อย ให้คลิกชื่อหมวดหลักเพื่อย้อนกลับได้
      href: secondSegment ? `/${firstSegment}` : undefined,
      icon: mainRoute.icon,
    });
  } else {
    // กรณี fallback ให้แสดง Dashboard เป็นค่าเริ่มต้น
    crumbs.push({
      label: "Dashboard",
      href: "/dashboard",
      icon: LayoutDashboard,
    });
  }

  // ชั้นที่ 2: หน้าย่อย (หน้าอ่านบทเรียน หรือ หน้าเล่นด่าน Lab)
  if (firstSegment === "learning-path" && secondSegment) {
    crumbs.push({
      label: lessonTitle ?? secondSegment,
      icon: FileText,
    });
  } else if (firstSegment === "challenges" && secondSegment) {
    crumbs.push({
      label: `LAB: ${secondSegment}`,
      icon: Flag,
    });
  }

  return (
    <div className="w-full bg-[#BEBEBE] text-[#1C1A16] px-6 lg:px-12 py-1.5 border-b border-[#31302E]/15">
      <div className="breadcrumbs text-xs font-bold p-0">
        <ul>
          {crumbs.map((item, idx) => {
            const Icon = item.icon;
            const isLast = idx === crumbs.length - 1;

            return (
              <li key={idx}>
                {item.href && !isLast ? (
                  <Link
                    href={item.href}
                    className="inline-flex items-center gap-1.5 text-[#1C1A16] hover:text-[#0B7A72] transition-colors"
                  >
                    <Icon className="w-3.5 h-3.5" />
                    {item.label}
                  </Link>
                ) : (
                  <span className="inline-flex items-center gap-1.5 text-[#1C1A16]">
                    <Icon className="w-3.5 h-3.5" />
                    {item.label}
                  </span>
                )}
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}
