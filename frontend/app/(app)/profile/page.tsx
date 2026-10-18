"use client";

import { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { Image as ImageIcon, Settings, X, Loader2 } from "lucide-react";
import { SVG_ASSETS } from "@/lib/assets";
import { fileToCardImage } from "@/lib/cardImages";
import {
  getUser,
  apiMe,
  apiUpdateProfile,
  apiChangePassword,
  isLoggedIn,
  type User,
} from "@/lib/api";

function formatJoin(iso?: string): string {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleDateString("th-TH", {
      day: "numeric",
      month: "short",
      year: "numeric",
    });
  } catch {
    return "";
  }
}

export default function ProfilePage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);

  // รูปโปรไฟล์
  const fileRef = useRef<HTMLInputElement>(null);
  const [avatarBusy, setAvatarBusy] = useState(false);
  const [pageMsg, setPageMsg] = useState("");
  const [pageErr, setPageErr] = useState("");

  // โมดอลตั้งค่า
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [curPw, setCurPw] = useState("");
  const [newPw, setNewPw] = useState("");
  const [confirmPw, setConfirmPw] = useState("");
  const [saving, setSaving] = useState(false);
  const [formMsg, setFormMsg] = useState("");
  const [formErr, setFormErr] = useState("");

  useEffect(() => {
    if (!isLoggedIn()) {
      router.replace("/login");
      return;
    }
    setUser(getUser()); // โชว์ทันทีจากที่ cache ไว้
    apiMe()
      .then((r) => setUser(r.user)) // แล้วดึงล่าสุดจาก server
      .catch(() => {
        /* token หมดอายุ ฯลฯ — ปล่อยให้ guard อื่นจัดการ */
      });
  }, [router]);

  const displayName = user?.display_name || user?.username || "";
  const avatarSrc = user?.avatar || SVG_ASSETS.defaultAvatar;

  async function handlePickAvatar(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setPageMsg("");
    setPageErr("");
    setAvatarBusy(true);
    try {
      const dataUrl = await fileToCardImage(file); // ย่อรูปให้เล็กก่อน
      const r = await apiUpdateProfile({ avatar: dataUrl });
      setUser((prev) => (prev ? { ...prev, ...r.user } : r.user));
      setPageMsg("เปลี่ยนรูปโปรไฟล์แล้ว ✓");
    } catch (err) {
      setPageErr(err instanceof Error ? err.message : "เปลี่ยนรูปไม่สำเร็จ");
    } finally {
      setAvatarBusy(false);
    }
  }

  function openSettings() {
    setName(displayName);
    setCurPw("");
    setNewPw("");
    setConfirmPw("");
    setFormMsg("");
    setFormErr("");
    setOpen(true);
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    if (!user) return;
    setFormMsg("");
    setFormErr("");

    const nameChanged = name.trim() && name.trim() !== displayName;
    const wantPw = curPw || newPw || confirmPw;

    if (!nameChanged && !wantPw) {
      setFormErr("ยังไม่มีอะไรเปลี่ยน");
      return;
    }
    if (wantPw) {
      if (newPw.length < 8) {
        setFormErr("รหัสผ่านใหม่ต้องยาวอย่างน้อย 8 ตัวอักษร");
        return;
      }
      if (newPw !== confirmPw) {
        setFormErr("ยืนยันรหัสผ่านไม่ตรงกัน");
        return;
      }
      if (!curPw) {
        setFormErr("กรอกรหัสผ่านปัจจุบันด้วย");
        return;
      }
    }

    setSaving(true);
    try {
      if (nameChanged) {
        const r = await apiUpdateProfile({ display_name: name.trim() });
        setUser((prev) => (prev ? { ...prev, ...r.user } : r.user));
      }
      if (wantPw) {
        await apiChangePassword(curPw, newPw);
      }
      setFormMsg("บันทึกแล้ว ✓");
      setCurPw("");
      setNewPw("");
      setConfirmPw("");
      setTimeout(() => setOpen(false), 700);
    } catch (err) {
      setFormErr(err instanceof Error ? err.message : "บันทึกไม่สำเร็จ");
    } finally {
      setSaving(false);
    }
  }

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
          {/* Avatar ใหญ่ */}
          <div className="absolute -top-20 left-6 lg:left-20 w-36 h-36 md:w-40 md:h-40 rounded-full bg-[#F2F4F1] border-[6px] border-[#1C1A16] overflow-hidden flex items-center justify-center shadow-lg">
            {avatarBusy ? (
              <Loader2 className="w-8 h-8 animate-spin text-[#0B7A72]" />
            ) : (
              <img
                src={avatarSrc}
                alt="Avatar"
                className="w-full h-full object-cover"
              />
            )}
          </div>

          {/* ปุ่มเปลี่ยนรูป + ตั้งค่า */}
          <div className="flex justify-end items-center gap-3 pt-6">
            <input
              ref={fileRef}
              type="file"
              accept="image/png,image/jpeg,image/webp"
              onChange={handlePickAvatar}
              className="hidden"
            />
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              disabled={avatarBusy}
              className="inline-flex items-center gap-2 bg-[#F2F4F1] text-[#1C1A16] px-4 py-2 rounded-lg text-xs font-bold hover:bg-[#BEBEBE] transition-colors cursor-pointer shadow-sm disabled:opacity-60"
            >
              <ImageIcon className="w-4 h-4" /> เปลี่ยนรูปโปรไฟล์
            </button>

            <button
              type="button"
              onClick={openSettings}
              className="inline-flex items-center gap-2 bg-[#FFB020] text-[#1C1A16] px-5 py-2 rounded-lg text-xs font-bold hover:bg-[#FFB020]/90 transition-colors cursor-pointer shadow-sm"
            >
              <Settings className="w-4 h-4" /> ตั้งค่า
            </button>
          </div>

          {/* ข้อมูล */}
          <div className="pt-12 md:pt-14 lg:pl-8">
            <h2 className="text-2xl md:text-3xl font-bold text-[#F2F4F1] tracking-wide mb-1.5 uppercase">
              {displayName || "—"}
            </h2>
            <p className="text-xs font-bold text-[#BEBEBE] mb-3">
              {user?.email}
              {user?.created_at ? ` · เข้าร่วมเมื่อ ${formatJoin(user.created_at)}` : ""}
            </p>

            {(pageMsg || pageErr) && (
              <p
                className={`text-xs font-bold mb-6 ${
                  pageErr ? "text-[#FFB020]" : "text-[#4ADE80]"
                }`}
              >
                {pageErr || pageMsg}
              </p>
            )}

            <div className="max-w-[420px] flex flex-col gap-6 mt-4">
              <div>
                <label className="block text-sm font-bold text-[#F2F4F1] mb-2">
                  Username <span className="text-[#BEBEBE]/60">(ใช้ login — แก้ไม่ได้)</span>
                </label>
                <div className="w-full bg-[#BEBEBE]/35 border border-dashed border-[#1C1A16] rounded-xl px-4 py-3 text-sm font-bold text-[#F2F4F1]/85 select-none">
                  {user?.username || "—"}
                </div>
              </div>

              <div>
                <label className="block text-sm font-bold text-[#F2F4F1] mb-2">
                  E-mail
                </label>
                <div className="w-full bg-[#BEBEBE]/35 border border-dashed border-[#1C1A16] rounded-xl px-4 py-3 text-sm font-bold text-[#F2F4F1]/85 select-none">
                  {user?.email || "—"}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ================= SETTING MODAL ================= */}
      {open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs px-4">
          <div className="bg-[#1C1A16] border border-[#31302E] text-[#F2F4F1] w-full max-w-[420px] rounded-2xl p-8 shadow-2xl relative">
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="absolute top-5 right-5 text-[#BEBEBE] hover:text-[#F2F4F1] transition-colors cursor-pointer"
            >
              <X className="w-5 h-5" />
            </button>

            <h3 className="text-2xl font-bold text-[#FFB020] tracking-wider mb-6 text-center">
              SETTING
            </h3>

            <form onSubmit={handleSave} className="flex flex-col gap-4">
              <div>
                <label className="block text-xs font-bold text-[#F2F4F1] mb-1.5">
                  ชื่อที่โชว์ (Display name)
                </label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full bg-[#F2F4F1] text-[#1C1A16] rounded-lg px-3.5 py-2.5 text-xs font-bold outline-none focus:ring-2 focus:ring-[#0B7A72]"
                />
              </div>

              <div className="border-t border-[#31302E] pt-4">
                <p className="text-[11px] font-bold text-[#BEBEBE] mb-3">
                  เปลี่ยนรหัสผ่าน (เว้นว่างไว้ถ้าไม่เปลี่ยน)
                </p>
                <div className="flex flex-col gap-3">
                  <input
                    type="password"
                    value={curPw}
                    onChange={(e) => setCurPw(e.target.value)}
                    placeholder="รหัสผ่านปัจจุบัน"
                    autoComplete="current-password"
                    className="w-full bg-[#F2F4F1] text-[#1C1A16] rounded-lg px-3.5 py-2.5 text-xs font-bold outline-none focus:ring-2 focus:ring-[#0B7A72]"
                  />
                  <input
                    type="password"
                    value={newPw}
                    onChange={(e) => setNewPw(e.target.value)}
                    placeholder="รหัสผ่านใหม่ (อย่างน้อย 8 ตัว)"
                    autoComplete="new-password"
                    className="w-full bg-[#F2F4F1] text-[#1C1A16] rounded-lg px-3.5 py-2.5 text-xs font-bold outline-none focus:ring-2 focus:ring-[#0B7A72]"
                  />
                  <input
                    type="password"
                    value={confirmPw}
                    onChange={(e) => setConfirmPw(e.target.value)}
                    placeholder="ยืนยันรหัสผ่านใหม่"
                    autoComplete="new-password"
                    className="w-full bg-[#F2F4F1] text-[#1C1A16] rounded-lg px-3.5 py-2.5 text-xs font-bold outline-none focus:ring-2 focus:ring-[#0B7A72]"
                  />
                </div>
              </div>

              {(formMsg || formErr) && (
                <p
                  className={`text-xs font-bold text-center ${
                    formErr ? "text-[#FFB020]" : "text-[#4ADE80]"
                  }`}
                >
                  {formErr || formMsg}
                </p>
              )}

              <div className="flex items-center justify-center gap-4 mt-2">
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex items-center gap-2 bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-xs py-2.5 px-8 rounded-lg transition-colors cursor-pointer disabled:opacity-60"
                >
                  {saving && <Loader2 className="w-4 h-4 animate-spin" />}
                  ยืนยัน
                </button>
                <button
                  type="button"
                  onClick={() => setOpen(false)}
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
