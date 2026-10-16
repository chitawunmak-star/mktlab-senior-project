"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Eye, EyeOff, LogIn, X } from "lucide-react";
import Logo from "@/components/Logo";
import AuthCard from "@/components/AuthCard";
import { SVG_ASSETS } from "@/lib/assets";
import { apiLogin } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      // เรียก backend: ถ้าผ่าน apiLogin จะเก็บ token ให้อัตโนมัติ
      await apiLogin(username, password);
      // เข้าสู่ระบบสำเร็จ -> ไปหน้า dashboard
      router.push("/dashboard");
    } catch (err) {
      // backend ตอบ error (เช่นรหัสผิด) -> โชว์ข้อความ
      setError(err instanceof Error ? err.message : "เข้าสู่ระบบไม่สำเร็จ");
      setLoading(false);
    }
  }

  return (
    <div className="relative min-h-screen bg-[#F2F4F1] flex flex-col items-center justify-center px-4 py-12 overflow-hidden">
      {/* พื้นหลัง SVG ตกแต่ง ($ ; { } >_) */}
      <img
        src={SVG_ASSETS.loginBg}
        alt=""
        aria-hidden="true"
        className="pointer-events-none select-none absolute inset-0 w-full h-full object-contain max-w-[1100px] mx-auto opacity-90"
      />

      <div className="relative z-10 mb-7">
        <Logo darkText clickable={false} className="text-4xl md:text-5xl" />
      </div>

      {/* การ์ดฟอร์ม Login */}
      <div className="relative z-10 w-full flex justify-center">
        <AuthCard tagline="PENETRATION TESTING TRAINING PLATFORM">
          <form onSubmit={handleSubmit} className="flex flex-col">
            <label className="block text-xs font-bold text-[#F2F4F1] mb-1.5">
              Username
            </label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full bg-[#BEBEBE] text-[#1C1A16] rounded-md px-3.5 py-2.5 text-sm font-bold mb-4 outline-none focus:ring-2 focus:ring-[#0B7A72]"
            />

            <label className="block text-xs font-bold text-[#F2F4F1] mb-1.5">
              Password
            </label>
            <div className="relative">
              <input
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-[#BEBEBE] text-[#1C1A16] rounded-md px-3.5 pr-10 py-2.5 text-sm font-bold outline-none focus:ring-2 focus:ring-[#0B7A72]"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-[#31302E] hover:text-[#1C1A16] cursor-pointer"
              >
                {showPassword ? (
                  <EyeOff className="w-5 h-5" />
                ) : (
                  <Eye className="w-5 h-5" />
                )}
              </button>
            </div>

            <div className="flex justify-end mt-2 mb-6">
              <Link
                href="#"
                className="text-[11px] text-[#F2F4F1] underline hover:text-[#FFB020]"
              >
                ลืมรหัสผ่าน
              </Link>
            </div>

            {/* โชว์ข้อความผิดพลาดจาก backend (เช่น รหัสผ่านไม่ถูกต้อง) */}
            {error && (
              <div className="text-xs text-[#FFB020] font-bold mb-4 flex items-center gap-1.5">
                <X className="w-5 h-5" /> {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-sm py-3 px-12 rounded-md mx-auto transition-colors cursor-pointer inline-flex items-center gap-1 disabled:opacity-60 disabled:cursor-not-allowed"
            >
              <LogIn className="w-5 h-5" />
              {loading ? "กำลังเข้าสู่ระบบ..." : "เข้าสู่ระบบ"}
            </button>
          </form>

          <div className="flex items-center gap-4 my-6 text-xs text-[#F2F4F1]">
            <span className="flex-1 h-px bg-[#BEBEBE]/50" />
            หรือ
            <span className="flex-1 h-px bg-[#BEBEBE]/50" />
          </div>

          <p className="text-center text-xs text-[#F2F4F1] font-bold">
            ยังไม่มีบัญชี?{" "}
            <Link
              href="/register"
              className="text-[#0B7A72] hover:underline ml-1"
            >
              สมัครสมาชิก
            </Link>
          </p>
        </AuthCard>
      </div>
    </div>
  );
}
