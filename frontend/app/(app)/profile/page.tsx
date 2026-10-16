"use client";

import { useState } from "react";
import { Image as ImageIcon, Settings, X } from "lucide-react";
import { SVG_ASSETS } from "@/lib/assets";

export default function ProfilePage() {
  // State สำหรับเปิด-ปิด Popup ตั้งค่า (SETTING)
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);

  // State สำหรับฟอร์มตั้งค่า
  const [name, setName] = useState("newbie01");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const handleUpdateSettings = (e: React.FormEvent) => {
    e.preventDefault();
    // TODO: ส่งข้อมูลอัปเดตไปที่ Backend
    setIsSettingsOpen(false);
  };

  return (
    <div className="relative flex-1 flex flex-col">
      <div className="pb-24">
        <div className="text-xs font-bold text-[#0B7A72] mb-0.5">
          root@mktlab:~$ whoami
        </div>
        <h1 className="text-4xl md:text-5xl font-bold text-[#842E2E] tracking-tight">
          PROFILE
        </h1>
      </div>

      <div className="relative flex-1 w-screen left-1/2 -translate-x-1/2 bg-[#31302E] text-[#F2F4F1] -mb-8 pb-16">
        <div className="max-w-[1180px] mx-auto px-6 lg:px-12 relative">
          {/* รูป Avatar กลมขนาดใหญ่ คาบเกี่ยวเส้นแบ่งครึ่งบน-ครึ่งล่าง */}
          <div className="absolute -top-20 left-6 lg:left-20 w-36 h-36 md:w-40 md:h-40 rounded-full bg-[#F2F4F1] border-[6px] border-[#1C1A16] overflow-hidden flex items-center justify-center shadow-lg">
            <img
              src={SVG_ASSETS.defaultAvatar}
              alt="Avatar"
              className="w-full h-full object-cover"
            />
          </div>

          {/* ปุ่ม เปลี่ยนรูปโปรไฟล์ & ตั้งค่า */}
          <div className="flex justify-end items-center gap-3 pt-6">
            <button
              type="button"
              className="inline-flex items-center gap-2 bg-[#F2F4F1] text-[#1C1A16] px-4 py-2 rounded-lg text-xs font-bold hover:bg-[#BEBEBE] transition-colors cursor-pointer shadow-sm"
            >
              <ImageIcon className="w-4 h-4" /> เปลี่ยนรูปโปรไฟล์
            </button>

            <button
              type="button"
              onClick={() => setIsSettingsOpen(true)}
              className="inline-flex items-center gap-2 bg-[#FFB020] text-[#1C1A16] px-5 py-2 rounded-lg text-xs font-bold hover:bg-[#FFB020]/90 transition-colors cursor-pointer shadow-sm"
            >
              <Settings className="w-4 h-4" /> ตั้งค่า
            </button>
          </div>

          {/* ข้อมูลชื่อ และ ช่องแสดง Username / E-mail */}
          <div className="pt-12 md:pt-14 lg:pl-8">
            <h2 className="text-2xl md:text-3xl font-bold text-[#F2F4F1] tracking-wide mb-1.5">
              NEWBIE01
            </h2>
            <p className="text-xs font-bold text-[#BEBEBE] mb-10">
              newbie01@example.com · เข้าร่วมเมื่อ 12 มิ.ย. 2569
            </p>

            {/* ช่อง Username & E-mail สีเทาขอบเส้นประ */}
            <div className="max-w-[420px] flex flex-col gap-6">
              <div>
                <label className="block text-sm font-bold text-[#F2F4F1] mb-2">
                  Username
                </label>
                <div className="w-full bg-[#BEBEBE]/35 border border-dashed border-[#1C1A16] rounded-xl px-4 py-3 text-sm font-bold text-[#F2F4F1]/85 select-none">
                  newbie01
                </div>
              </div>

              <div>
                <label className="block text-sm font-bold text-[#F2F4F1] mb-2">
                  E-mail
                </label>
                <div className="w-full bg-[#BEBEBE]/35 border border-dashed border-[#1C1A16] rounded-xl px-4 py-3 text-sm font-bold text-[#F2F4F1]/85 select-none">
                  newbie01@example.com
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ================= SETTING POPUP / MODAL ================= */}
      {isSettingsOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs px-4">
          <div className="bg-[#1C1A16] border border-[#31302E] text-[#F2F4F1] w-full max-w-[420px] rounded-2xl p-8 shadow-2xl relative animate-in fade-in zoom-in-95 duration-150">
            {/* ปุ่มปิด (X) มุมขวาบน */}
            <button
              type="button"
              onClick={() => setIsSettingsOpen(false)}
              className="absolute top-5 right-5 text-[#BEBEBE] hover:text-[#F2F4F1] transition-colors cursor-pointer"
            >
              <X className="w-5 h-5" />
            </button>

            {/* หัวข้อ SETTING */}
            <h3 className="text-2xl font-bold text-[#FFB020] tracking-wider mb-6 text-center">
              SETTING
            </h3>

            {/* ฟอร์มตั้งค่า */}
            <form
              onSubmit={handleUpdateSettings}
              className="flex flex-col gap-4"
            >
              <div>
                <label className="block text-xs font-bold text-[#F2F4F1] mb-1.5">
                  Name
                </label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full bg-[#F2F4F1] text-[#1C1A16] rounded-lg px-3.5 py-2.5 text-xs font-bold outline-none focus:ring-2 focus:ring-[#0B7A72]"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-[#F2F4F1] mb-1.5">
                  รหัสผ่านปัจจุบัน
                </label>
                <input
                  type="password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full bg-[#F2F4F1] text-[#1C1A16] rounded-lg px-3.5 py-2.5 text-xs font-bold outline-none focus:ring-2 focus:ring-[#0B7A72]"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-[#F2F4F1] mb-1.5">
                  รหัสผ่านใหม่
                </label>
                <input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full bg-[#F2F4F1] text-[#1C1A16] rounded-lg px-3.5 py-2.5 text-xs font-bold outline-none focus:ring-2 focus:ring-[#0B7A72]"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-[#F2F4F1] mb-1.5">
                  ยืนยันรหัสผ่าน
                </label>
                <input
                  type="password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full bg-[#F2F4F1] text-[#1C1A16] rounded-lg px-3.5 py-2.5 text-xs font-bold outline-none focus:ring-2 focus:ring-[#0B7A72]"
                />
              </div>

              {/* ปุ่ม ยืนยัน / ยกเลิก */}
              <div className="flex items-center justify-center gap-4 mt-6">
                <button
                  type="submit"
                  className="bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-xs py-2.5 px-8 rounded-lg transition-colors cursor-pointer"
                >
                  ยืนยัน
                </button>
                <button
                  type="button"
                  onClick={() => setIsSettingsOpen(false)}
                  className="bg-[#842E2E] hover:bg-[#842E2E]/90 text-[#F2F4F1] font-bold text-xs py-2.5 px-8 rounded-lg transition-colors cursor-pointer"
                >
                  ยกเลิก
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
