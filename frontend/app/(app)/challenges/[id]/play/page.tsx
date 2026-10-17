"use client";

import { useState, useEffect, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  Flag,
  Power,
  Globe,
  TerminalSquare,
  Check,
  X,
  Loader2,
  ArrowLeft,
  RefreshCw,
} from "lucide-react";
import {
  apiStartLab,
  apiSubmitFlag,
  apiStopLab,
  isLoggedIn,
  type LabConnection,
} from "@/lib/api";

export default function PlayPage() {
  const params = useParams();
  const challengeId = String(params.id);
  const router = useRouter();

  const [conn, setConn] = useState<LabConnection | null>(null);
  const [starting, setStarting] = useState(true);
  const [startError, setStartError] = useState("");

  const [flag, setFlag] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; msg: string } | null>(
    null
  );
  const [solved, setSolved] = useState(false);
  const [stopping, setStopping] = useState(false);

  // terminal ในเว็บ: หน่วงก่อนโหลด (ให้ ttyd พร้อม) + key ไว้สั่งรีโหลด iframe
  const [showTerm, setShowTerm] = useState(false);
  const [termKey, setTermKey] = useState(0);

  // กันไม่ให้สร้าง lab ซ้ำ (React dev mode เรียก effect 2 ครั้ง)
  const startedRef = useRef(false);

  useEffect(() => {
    if (!isLoggedIn()) {
      router.replace("/login");
      return;
    }
    if (startedRef.current) return;
    startedRef.current = true;

    apiStartLab(challengeId)
      .then(setConn)
      .catch((err) =>
        setStartError(
          err instanceof Error ? err.message : "สร้าง lab ไม่สำเร็จ"
        )
      )
      .finally(() => setStarting(false));
  }, [challengeId, router]);

  // พอได้ข้อมูล lab แล้ว หน่วง 2.5 วิ ค่อยโหลด terminal (ให้ ttyd ข้างใน container พร้อมก่อน)
  useEffect(() => {
    // ด่านเว็บรอแค่ web_url ส่วนด่าน OS รอ term_url
    if (!conn?.web_url && !conn?.term_url) return;
    const t = setTimeout(() => setShowTerm(true), 2500);
    return () => clearTimeout(t);
  }, [conn]);

  async function handleSubmitFlag(e: React.FormEvent) {
    e.preventDefault();
    if (!conn) return;
    setSubmitting(true);
    setResult(null);
    try {
      const r = await apiSubmitFlag(challengeId, conn.container_id, flag.trim());
      if (r.correct) {
        setSolved(true);
        setResult({ ok: true, msg: r.message ?? "ถูกต้อง! แก้สำเร็จ 🎉" });
      } else {
        setResult({ ok: false, msg: r.message ?? "flag ไม่ถูกต้อง ลองใหม่" });
      }
    } catch (err) {
      setResult({
        ok: false,
        msg: err instanceof Error ? err.message : "ส่ง flag ไม่สำเร็จ",
      });
    } finally {
      setSubmitting(false);
    }
  }

  async function handleStop() {
    setStopping(true);
    if (conn) {
      try {
        await apiStopLab(conn.container_id);
      } catch {
        // ถ้าหยุดไม่สำเร็จก็ปล่อยให้ reaper ฝั่ง lab ลบเองตาม ttl
      }
    }
    router.push("/challenges");
  }

  // ---- กำลังสร้าง lab (Docker ใช้เวลาหลายวินาที) ----
  if (starting) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center py-24 gap-3 text-[#31302E]">
        <Loader2 className="w-8 h-8 animate-spin text-[#0B7A72]" />
        <div className="font-bold">กำลังสร้าง Lab ให้คุณ... (อาจใช้เวลาสักครู่)</div>
      </div>
    );
  }

  // ---- สร้าง lab พลาด ----
  if (startError || !conn) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center py-24 gap-4">
        <div className="text-[#842E2E] font-bold text-center max-w-md">
          {startError || "ไม่พบข้อมูล lab"}
        </div>
        <Link
          href="/challenges"
          className="inline-flex items-center gap-2 bg-[#31302E] text-[#F2F4F1] font-bold text-sm py-2.5 px-6 rounded-lg"
        >
          <ArrowLeft className="w-4 h-4" />
          กลับไปหน้า Challenges
        </Link>
      </div>
    );
  }

  const sshPort = conn.ports?.ssh;
  // ด่านเว็บ (มี web_url) -> ฝังเว็บเป้าหมาย / ด่าน OS (ไม่มี web_url) -> โชว์ terminal
  const isWeb = !!conn.web_url;

  return (
    <div className="max-w-[920px]">
      {/* Header */}
      <div className="mb-6">
        <div className="text-xs font-bold text-[#0B7A72] mb-0.5">
          root@mktlab:~$ ./start {challengeId}
        </div>
        <h1 className="text-3xl md:text-4xl font-bold text-[#842E2E] tracking-tight">
          LAB: {challengeId}
        </h1>
      </div>

      {/* แถบสถานะ solved */}
      {solved && (
        <div className="mb-6 bg-[#0B7A72] text-[#F2F4F1] rounded-xl px-5 py-4 flex items-center gap-3 font-bold">
          <Check className="w-6 h-6" />
          คุณแก้ด่านนี้สำเร็จแล้ว! กลับไปดูที่ Dashboard ได้เลย
        </div>
      )}

      {/* ช่องทางเข้าเป้าหมาย — ปรับตามชนิดด่าน (เว็บ -> ฝังเว็บ / OS -> terminal) */}
      <div className="bg-[#31302E] text-[#F2F4F1] rounded-2xl p-6 mb-6">
        <div className="flex items-center justify-between gap-2 mb-3">
          <h2 className="text-lg font-bold flex items-center gap-2">
            {isWeb ? (
              <>
                <Globe className="w-5 h-5 text-[#FFB020]" />
                เว็บเป้าหมาย
              </>
            ) : (
              <>
                <TerminalSquare className="w-5 h-5 text-[#FFB020]" />
                Terminal (เข้าในฐานะผู้ใช้ player — คลิกในกรอบแล้วพิมพ์ได้เลย)
              </>
            )}
          </h2>

          <div className="flex items-center gap-3">
            {/* เว็บ: เปิดแท็บใหม่เผื่ออยากดูเต็มจอ */}
            {isWeb && conn.web_url && (
              <a
                href={conn.web_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 text-xs font-bold text-[#F2F4F1]/80 hover:text-[#FFB020]"
              >
                <Globe className="w-3.5 h-3.5" />
                เปิดแท็บใหม่
              </a>
            )}
            {/* โหลดใหม่ เผื่อกรอบว่างตอนโหลดครั้งแรก (service ยังไม่พร้อม) */}
            <button
              type="button"
              onClick={() => {
                setShowTerm(true);
                setTermKey((k) => k + 1);
              }}
              className="inline-flex items-center gap-1.5 text-xs font-bold text-[#F2F4F1]/80 hover:text-[#FFB020] cursor-pointer"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              โหลดใหม่
            </button>
          </div>
        </div>

        {/* กรอบฝัง: เว็บเป้าหมาย หรือ terminal (เลือกตามด่าน) + หน่วงให้ service พร้อมก่อน */}
        {showTerm ? (
          <iframe
            key={termKey}
            src={isWeb ? conn.web_url! : conn.term_url!}
            title={isWeb ? "Target Web" : "Lab Terminal"}
            className={`w-full rounded-xl border border-[#1C1A16] ${
              isWeb ? "h-[560px] bg-white" : "h-[440px] bg-black"
            }`}
          />
        ) : (
          <div
            className={`w-full rounded-xl border border-[#1C1A16] bg-black flex flex-col items-center justify-center gap-2 text-[#F2F4F1]/70 ${
              isWeb ? "h-[560px]" : "h-[440px]"
            }`}
          >
            <Loader2 className="w-6 h-6 animate-spin text-[#0B7A72]" />
            <span className="text-sm font-bold">
              {isWeb ? "กำลังเตรียมเว็บเป้าหมาย..." : "กำลังเตรียม Terminal..."}
            </span>
          </div>
        )}

        {/* ด่าน OS: โชว์ข้อมูล SSH เป็นทางเลือก (ด่านเว็บไม่ต้องมี) */}
        {!isWeb && sshPort && (
          <div className="bg-[#1C1A16] rounded-xl p-4 font-mono text-sm mt-4">
            <div className="flex items-center gap-2 text-[#FFB020] font-bold mb-2 font-sans">
              <TerminalSquare className="w-4 h-4" />
              หรือเข้าผ่าน SSH ในเครื่องตัวเอง
            </div>
            <div className="text-[#F2F4F1] select-all break-all">
              ssh {conn.ssh_user}@{conn.host} -p {sshPort}
            </div>
            <div className="mt-2 text-[#F2F4F1]/70">
              รหัสผ่าน:{" "}
              <span className="text-[#F2F4F1] select-all">
                {conn.ssh_password}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* ส่ง flag */}
      <div className="bg-[#31302E] text-[#F2F4F1] rounded-2xl p-6">
        <h2 className="text-lg font-bold mb-4 flex items-center gap-2">
          <Flag className="w-5 h-5 text-[#FFB020]" />
          ส่ง Flag
        </h2>

        <form onSubmit={handleSubmitFlag} className="flex flex-col gap-3">
          <input
            type="text"
            value={flag}
            onChange={(e) => setFlag(e.target.value)}
            placeholder="FLAG{...}"
            disabled={solved}
            className="w-full bg-[#BEBEBE] text-[#1C1A16] placeholder:text-[#31302E]/50 rounded-md px-4 py-3 text-sm font-mono font-bold outline-none focus:ring-2 focus:ring-[#0B7A72] disabled:opacity-60"
          />

          {/* ผลการตรวจ */}
          {result && (
            <div
              className={`flex items-center gap-2 text-sm font-bold ${
                result.ok ? "text-[#4ADE80]" : "text-[#FFB020]"
              }`}
            >
              {result.ok ? (
                <Check className="w-5 h-5" />
              ) : (
                <X className="w-5 h-5" />
              )}
              {result.msg}
            </div>
          )}

          <div className="flex items-center gap-3 mt-1">
            <button
              type="submit"
              disabled={submitting || solved || !flag.trim()}
              className="inline-flex items-center justify-center gap-2 bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-sm py-2.5 px-6 rounded-lg transition-colors cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed"
            >
              <Flag className="w-4 h-4" />
              {submitting ? "กำลังตรวจ..." : "ส่ง Flag"}
            </button>

            <button
              type="button"
              onClick={handleStop}
              disabled={stopping}
              className="inline-flex items-center justify-center gap-2 bg-[#842E2E] hover:bg-[#842E2E]/90 text-[#F2F4F1] font-bold text-sm py-2.5 px-6 rounded-lg transition-colors cursor-pointer disabled:opacity-60"
            >
              <Power className="w-4 h-4" />
              {stopping ? "กำลังจบ..." : "จบ Lab"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
