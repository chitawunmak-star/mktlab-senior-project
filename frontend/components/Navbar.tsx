"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Settings, LogOut, Shield } from "lucide-react";
import Logo from "./Logo";
import Breadcrumbs from "./Breadcrumbs";
import { SVG_ASSETS } from "@/lib/assets";
import { clearToken, isAdmin, getUser } from "@/lib/api";

const NAV_LINKS = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/challenges", label: "Challenges" },
  { href: "/learning-path", label: "Learning Path" },
  { href: "/handbook", label: "Handbook" },
];

export default function Navbar({
  avatarUrl = SVG_ASSETS.defaultAvatar,
}: {
  avatarUrl?: string;
}) {
  const pathname = usePathname();
  const router = useRouter();

  // เช็ค admin + รูปโปรไฟล์ หลัง mount (อ่าน localStorage ได้เฉพาะฝั่ง browser)
  const [showAdmin, setShowAdmin] = useState(false);
  const [avatar, setAvatar] = useState<string>(avatarUrl);

  useEffect(() => {
    setShowAdmin(isAdmin());
    // รูปจากบัญชีที่ login อยู่ (ถ้าไม่มีก็ใช้ค่า default ที่ส่งมาทาง prop)
    setAvatar(getUser()?.avatar || avatarUrl);
  }, [pathname, avatarUrl]);

  // ฟังก์ชันช่วยปิด Dropdown เมื่อกดเลือกเมนูแล้ว
  const closeDropdown = () => {
    if (document.activeElement instanceof HTMLElement) {
      document.activeElement.blur();
    }
  };

  return (
    <header className="w-full sticky top-0 z-50">
      {/* ================= DAISYUI NAVBAR ================= */}
      <div className="navbar bg-[#31302E] text-[#F2F4F1] px-6 lg:px-12 min-h-[72px] flex justify-between items-center">
        {/* Left: Logo (คลิกกลับหน้า Home) */}
        <div className="navbar-start w-auto">
          <Logo className="font-semibold text-2xl md:text-[28px]" />
        </div>

        {/* Right: Menu Links + Avatar Click Popup */}
        <div className="navbar-end w-auto flex items-center gap-6 lg:gap-9">
          <nav className="hidden md:flex items-center gap-6 lg:gap-8">
            {NAV_LINKS.map(({ href, label }) => {
              const active =
                pathname === href || pathname.startsWith(`${href}/`);
              return (
                <Link
                  key={href}
                  href={href}
                  className={`text-[15px] font-bold transition-colors ${
                    active
                      ? "text-[#0B7A72]"
                      : "text-[#F2F4F1] hover:text-[#0B7A72]"
                  }`}
                >
                  {label}
                </Link>
              );
            })}

            {/* ลิงก์ Admin — โชว์เฉพาะผู้ดูแลระบบ */}
            {showAdmin && (
              <Link
                href="/admin"
                className={`inline-flex items-center gap-1.5 text-[15px] font-bold transition-colors ${
                  pathname.startsWith("/admin")
                    ? "text-[#FFB020]"
                    : "text-[#FFB020]/80 hover:text-[#FFB020]"
                }`}
              >
                <Shield className="w-4 h-4" />
                Admin
              </Link>
            )}
          </nav>

          {/* Avatar Rounded + Click Popup */}
          <div className="dropdown dropdown-end">
            <div
              tabIndex={0}
              role="button"
              className="avatar cursor-pointer"
              aria-label="เมนูโปรไฟล์"
            >
              <div className="w-11 h-11 rounded-full bg-[#F2F4F1] border-2 border-[#1C1A16] overflow-hidden flex items-center justify-center">
                <img
                  src={avatar}
                  alt="User Avatar"
                  className="w-full h-full object-cover"
                />
              </div>
            </div>

            <ul
              tabIndex={0}
              className="dropdown-content menu bg-[#1C1A16] text-[#F2F4F1] rounded-xl z-50 w-48 p-2.5 shadow-2xl border border-[#31302E] mt-2 gap-1"
            >
              <li>
                <Link
                  href="/profile"
                  onClick={closeDropdown}
                  className="flex items-center gap-3 px-3 py-2.5 text-sm font-bold rounded-lg hover:bg-[#31302E] hover:text-[#FFB020]"
                >
                  <Settings className="w-4 h-4" />
                  ตั้งค่าบัญชี
                </Link>
              </li>
              <li>
                <button
                  type="button"
                  onClick={() => {
                    closeDropdown();
                    clearToken(); // ล้าง token ออกจาก browser (ออกจากระบบจริง)
                    router.replace("/login"); // replace: กด back แล้วไม่กลับเข้า dashboard
                  }}
                  className="flex items-center gap-3 px-3 py-2.5 text-sm font-bold rounded-lg hover:bg-[#842E2E] hover:text-[#F2F4F1]"
                >
                  <LogOut className="w-4 h-4" />
                  ออกระบบ
                </button>
              </li>
            </ul>
          </div>
        </div>
      </div>

      {/* ================= DAISYUI BREADCRUMBS WITH ICONS ================= */}
      <Breadcrumbs />
    </header>
  );
}
