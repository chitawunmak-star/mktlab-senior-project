"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Eye, EyeOff, X, UserRoundPlus } from "lucide-react";
import Logo from "@/components/Logo";
import AuthCard from "@/components/AuthCard";
import { SVG_ASSETS } from "@/lib/assets";
import { apiRegister } from "@/lib/api";

export default function SignUp() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    // เช็คฝั่ง frontend ก่อน: รหัสผ่าน 2 ช่องต้องตรงกัน
    if (password !== confirmPassword) {
      setError("รหัสผ่านทั้งสองช่องไม่ตรงกัน");
      return;
    }
    setError("");
    setLoading(true);
    try {
      // เรียก backend สมัครสมาชิก: ถ้าผ่าน apiRegister จะเก็บ token ให้เลย
      await apiRegister(username, email, password);
      // สมัครสำเร็จ (ได้ token แล้ว) -> เข้า dashboard เลย ไม่ต้อง login ซ้ำ
      router.push("/dashboard");
    } catch (err) {
      // backend ตอบ error (เช่น username/email ซ้ำ, รหัสสั้นไป)
      setError(err instanceof Error ? err.message : "สมัครสมาชิกไม่สำเร็จ");
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#F2F4F1] flex flex-col items-center justify-center px-6 py-10">
      <div className="mb-8">
        <Logo darkText clickable={false} className="text-4xl md:text-5xl" />
      </div>

      {/* คอนเทนเนอร์ 2 คอลัมน์: ซ้ายการ์ดสมัครสมาชิก / ขวารูปอ่านหนังสือพิมพ์ */}
      <div className="w-full max-w-[980px] grid grid-cols-1 lg:grid-cols-[1.1fr_0.9fr] gap-12 items-center">
        <div className="flex justify-center lg:justify-start">
          <AuthCard tagline="CREATE NEW ACCOUNT">
            <form onSubmit={handleSubmit} className="flex flex-col">
              <label className="block text-xs font-bold text-[#F2F4F1] mb-1.5">
                Username
              </label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="newbie01"
                className="w-full bg-[#BEBEBE] text-[#1C1A16] placeholder:text-[#31302E]/60 rounded-md px-3.5 py-2.5 text-sm font-bold mb-4 outline-none focus:ring-2 focus:ring-[#0B7A72]"
              />
              <label className="block text-xs font-bold text-[#F2F4F1] mb-1.5">
                E-mail
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="newbie01@example.com"
                className="w-full bg-[#BEBEBE] text-[#1C1A16] placeholder:text-[#31302E]/60 rounded-md px-3.5 py-2.5 text-sm font-bold mb-4 outline-none focus:ring-2 focus:ring-[#0B7A72]"
              />
              <label className="block text-xs font-bold text-[#F2F4F1] mb-1.5">
                Password
              </label>
              <div className="relative mb-4">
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
              <label className="block text-xs font-bold text-[#F2F4F1] mb-1.5">
                Confirm password
              </label>
              <div className="relative mb-3">
                <input
                  type={showConfirmPassword ? "text" : "password"}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  className="w-full bg-[#BEBEBE] text-[#1C1A16] rounded-md px-3.5 pr-10 py-2.5 text-sm font-bold outline-none focus:ring-2 focus:ring-[#0B7A72]"
                />
                <button
                  type="button"
                  onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-[#31302E] hover:text-[#1C1A16] cursor-pointer"
                >
                  {showConfirmPassword ? (
                    <EyeOff className="w-5 h-5" />
                  ) : (
                    <Eye className="w-5 h-5" />
                  )}
                </button>
              </div>
              {/* โชว์ข้อความผิดพลาด */}
              {error && (
                <div className="text-xs text-[#FFB020] font-bold mb-3 flex items-center gap-1.5">
                  <X className="w-5 h-5" /> {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-sm py-3 px-10 rounded-md mx-auto mt-4 transition-colors cursor-pointer inline-flex items-center gap-1 disabled:opacity-60 disabled:cursor-not-allowed"
              >
                <UserRoundPlus className="w-5 h-5" />
                {loading ? "กำลังสมัคร..." : "สมัครสมาชิก"}
              </button>
            </form>

            <div className="flex items-center gap-4 my-5 text-xs text-[#F2F4F1]">
              <span className="flex-1 h-px bg-[#BEBEBE]/50" />
              หรือ
              <span className="flex-1 h-px bg-[#BEBEBE]/50" />
            </div>

            <p className="text-center text-xs text-[#F2F4F1] font-bold">
              มีบัญชีอยู่แล้ว?{" "}
              <Link
                href="/login"
                className="text-[#0B7A72] hover:underline ml-1"
              >
                เข้าสู่ระบบ
              </Link>
            </p>
          </AuthCard>
        </div>

        {/* รูปประกอบด้านขวา */}
        <div className="hidden lg:flex flex-col items-center">
          <img
            src={SVG_ASSETS.registerNewspaper}
            alt="Join With Us"
            className="w-full max-w-[300px] h-auto object-contain"
          />
          <div className="w-full text-right pr-8 mt-2 text-sm font-bold tracking-wider text-[#1C1A16]">
            JOIN WITH US
          </div>
        </div>
      </div>
    </div>
  );
}
