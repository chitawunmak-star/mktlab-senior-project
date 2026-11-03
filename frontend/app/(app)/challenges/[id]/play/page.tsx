"use client";

import { useState, useEffect, useRef, useCallback } from "react";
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
  HelpCircle,
  Lightbulb,
  Send,
} from "lucide-react";
import {
  apiStartLab,
  apiSubmitFlag,
  apiStopLab,
  apiPrelabQuestion,
  apiPrelabVerify,
  apiHintState,
  apiHintNext,
  isLoggedIn,
  type LabConnection,
  type PrelabQuestion,
  type HintState,
} from "@/lib/api";

export default function PlayPage() {
  const params = useParams();
  const challengeId = String(params.id);
  const router = useRouter();

  // phase: "gate" = ตอบคำถามก่อน, "lab" = เข้าทำ lab จริง
  const [phase, setPhase] = useState<"gate" | "lab">("gate");

  // ----- pre-lab gate -----
  const [gateLoading, setGateLoading] = useState(true);
  const [question, setQuestion] = useState<PrelabQuestion | null>(null);
  const [choiceKey, setChoiceKey] = useState<number | null>(null);
  const [textAnswer, setTextAnswer] = useState("");
  const [checking, setChecking] = useState(false);
  const [gateResult, setGateResult] = useState<{
    ok: boolean;
    msg: string;
    hint?: string;
  } | null>(null);

  // ----- lab -----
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

  // ----- hint (ขอคำใบ้ เสียแต้ม) -----
  const [hintState, setHintState] = useState<HintState | null>(null);
  const [hintBusy, setHintBusy] = useState(false);
  const [hintErr, setHintErr] = useState("");
  const [hintOpen, setHintOpen] = useState(false); // เปิด/ปิดกล่องคำใบ้
  const [currentHint, setCurrentHint] = useState(""); // โชว์เฉพาะคำใบ้ล่าสุด

  const [showTerm, setShowTerm] = useState(false);
  const [termKey, setTermKey] = useState(0);

  const startedRef = useRef(false);

  // ---- ขั้นแรก: ตรวจ login + ดึงคำถามก่อนเข้า lab ----
  useEffect(() => {
    if (!isLoggedIn()) {
      router.replace("/login");
      return;
    }
    apiPrelabQuestion(challengeId)
      .then((r) => {
        if (!r.question) {
          setPhase("lab"); // ด่านนี้ไม่มีคำถาม -> เข้า lab เลย
        } else {
          setQuestion(r.question);
        }
      })
      .catch(() => setPhase("lab")) // ดึงคำถามพลาด -> ไม่บล็อกการเล่น
      .finally(() => setGateLoading(false));
  }, [challengeId, router]);

  // ---- พอผ่าน gate (phase = lab) ค่อยสร้าง lab ----
  useEffect(() => {
    if (phase !== "lab") return;
    if (startedRef.current) return;
    startedRef.current = true;

    apiStartLab(challengeId)
      .then(setConn)
      .catch((err) =>
        setStartError(err instanceof Error ? err.message : "สร้าง lab ไม่สำเร็จ")
      )
      .finally(() => setStarting(false));
  }, [phase, challengeId]);

  // ---- หน่วงก่อนโหลด iframe (ให้ service ใน container พร้อม) ----
  useEffect(() => {
    if (!conn?.web_url && !conn?.term_url) return;
    const t = setTimeout(() => setShowTerm(true), 2500);
    return () => clearTimeout(t);
  }, [conn]);

  // ---- พอเข้า lab: ดึงสถานะคำใบ้ (เหลือกี่ขั้น / ขอไปแล้วกี่ขั้น) ----
  useEffect(() => {
    if (phase !== "lab") return;
    apiHintState(challengeId)
      .then((s) => {
        setHintState(s);
        // ถ้าเคยขอไว้แล้ว โชว์คำใบ้ "ขั้นล่าสุด" ที่ปลดล็อกไว้
        if (s.revealed.length > 0) {
          setCurrentHint(s.revealed[s.revealed.length - 1]);
        }
      })
      .catch(() => {});
  }, [phase, challengeId]);

  async function requestHint() {
    setHintBusy(true);
    setHintErr("");
    try {
      const r = await apiHintNext(challengeId);
      // อัปเดตตัวนับ แล้วแทนที่คำใบ้เก่าด้วยอันล่าสุด (อันเก่าหายไป)
      setHintState((prev) =>
        prev
          ? { ...prev, used: r.used, total: r.total, cost: r.cost }
          : { total: r.total, used: r.used, cost: r.cost, revealed: [] }
      );
      setCurrentHint(r.hint);
    } catch (err) {
      setHintErr(err instanceof Error ? err.message : "ขอคำใบ้ไม่สำเร็จ");
    } finally {
      setHintBusy(false);
    }
  }

  const submitGate = useCallback(async () => {
    if (!question) return;
    const answer: number | string =
      question.type === "choice" ? (choiceKey ?? -1) : textAnswer.trim();
    if (question.type === "choice" && choiceKey === null) return;
    if (question.type === "command" && !textAnswer.trim()) return;

    setChecking(true);
    setGateResult(null);
    try {
      const r = await apiPrelabVerify(challengeId, question.id, answer);
      if (r.correct) {
        setGateResult({ ok: true, msg: "ตอบถูก! กำลังเข้า Lab..." });
        setTimeout(() => setPhase("lab"), 800);
      } else {
        setGateResult({
          ok: false,
          msg: "ยังไม่ถูก ลองอีกครั้ง",
          hint: r.hint,
        });
      }
    } catch (err) {
      setGateResult({
        ok: false,
        msg: err instanceof Error ? err.message : "ตรวจคำตอบไม่สำเร็จ",
      });
    } finally {
      setChecking(false);
    }
  }, [question, choiceKey, textAnswer, challengeId]);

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
        /* ปล่อยให้ reaper ลบเองตาม ttl */
      }
    }
    router.push("/challenges");
  }

  // ======================================================================
  // โหมด GATE — ตอบคำถามก่อนเข้า lab
  // ======================================================================
  if (phase === "gate") {
    return (
      <div className="max-w-[720px]">
        <div className="mb-6">
          <div className="text-xs font-bold text-[#0B7A72] mb-0.5">
            root@mktlab:~$ quiz {challengeId}
          </div>
          <h1 className="text-3xl md:text-4xl font-bold text-[#842E2E] tracking-tight">
            ก่อนเข้า Lab
          </h1>
          <p className="text-[#31302E] font-bold mt-2">
            ตอบคำถามให้ถูกก่อน เพื่อทวนความเข้าใจก่อนลงมือทำจริง
          </p>
        </div>

        {gateLoading ? (
          <div className="flex flex-col items-center justify-center py-20 gap-3 text-[#31302E]">
            <Loader2 className="w-7 h-7 animate-spin text-[#0B7A72]" />
            <div className="font-bold">กำลังสุ่มคำถาม...</div>
          </div>
        ) : question ? (
          <div className="bg-[#31302E] text-[#F2F4F1] rounded-2xl p-6">
            <div className="flex items-start gap-3 mb-5">
              <HelpCircle className="w-6 h-6 text-[#FFB020] shrink-0 mt-0.5" />
              <h2 className="text-lg font-bold leading-snug">
                {question.prompt}
              </h2>
            </div>

            {/* ---- แบบตัวเลือก ---- */}
            {question.type === "choice" && question.choices && (
              <div className="flex flex-col gap-2.5">
                {question.choices.map((c) => {
                  const active = choiceKey === c.key;
                  return (
                    <button
                      key={c.key}
                      type="button"
                      onClick={() => {
                        setChoiceKey(c.key);
                        setGateResult(null);
                      }}
                      className={`text-left px-4 py-3 rounded-xl text-sm font-bold border-2 transition-colors cursor-pointer ${
                        active
                          ? "bg-[#0B7A72] border-[#0B7A72] text-[#F2F4F1]"
                          : "bg-[#1C1A16] border-transparent text-[#F2F4F1]/90 hover:border-[#0B7A72]"
                      }`}
                    >
                      {c.text}
                    </button>
                  );
                })}
              </div>
            )}

            {/* ---- แบบพิมพ์คำตอบ/คำสั่ง ---- */}
            {question.type === "command" && (
              <div>
                <input
                  type="text"
                  value={textAnswer}
                  onChange={(e) => {
                    setTextAnswer(e.target.value);
                    setGateResult(null);
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") submitGate();
                  }}
                  placeholder="พิมพ์คำตอบ / คำสั่งที่นี่..."
                  className="w-full bg-[#BEBEBE] text-[#1C1A16] placeholder:text-[#31302E]/50 rounded-md px-4 py-3 text-sm font-mono font-bold outline-none focus:ring-2 focus:ring-[#0B7A72]"
                />
                <p className="text-[11px] text-[#F2F4F1]/50 mt-1.5">
                  พิมพ์ได้อิสระ — ระบบจะดูว่าคำตอบของคุณถูกต้องไหม
                </p>
              </div>
            )}

            {/* ---- ผลการตรวจ + hint ---- */}
            {gateResult && (
              <div className="mt-4">
                <div
                  className={`flex items-center gap-2 text-sm font-bold ${
                    gateResult.ok ? "text-[#4ADE80]" : "text-[#FFB020]"
                  }`}
                >
                  {gateResult.ok ? (
                    <Check className="w-5 h-5" />
                  ) : (
                    <X className="w-5 h-5" />
                  )}
                  {gateResult.msg}
                </div>
                {gateResult.hint && (
                  <div className="flex items-start gap-2 text-xs font-bold text-[#FFB020]/90 mt-2 bg-[#1C1A16] rounded-lg px-3 py-2">
                    <Lightbulb className="w-4 h-4 shrink-0 mt-0.5" />
                    <span>ใบ้: {gateResult.hint}</span>
                  </div>
                )}
              </div>
            )}

            <div className="flex items-center gap-3 mt-6">
              <button
                type="button"
                onClick={submitGate}
                disabled={
                  checking ||
                  gateResult?.ok ||
                  (question.type === "choice"
                    ? choiceKey === null
                    : !textAnswer.trim())
                }
                className="inline-flex items-center justify-center gap-2 bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-sm py-2.5 px-6 rounded-lg transition-colors cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed"
              >
                {checking ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Send className="w-4 h-4" />
                )}
                {checking ? "กำลังตรวจ..." : "ตอบ"}
              </button>
              <Link
                href="/challenges"
                className="inline-flex items-center gap-2 bg-[#1C1A16] text-[#F2F4F1] font-bold text-sm py-2.5 px-6 rounded-lg"
              >
                <ArrowLeft className="w-4 h-4" />
                ยกเลิก
              </Link>
            </div>
          </div>
        ) : null}
      </div>
    );
  }

  // ======================================================================
  // โหมด LAB — เข้าทำ lab จริง (หลังผ่าน gate)
  // ======================================================================

  if (starting) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center py-24 gap-3 text-[#31302E]">
        <Loader2 className="w-8 h-8 animate-spin text-[#0B7A72]" />
        <div className="font-bold">กำลังสร้าง Lab ให้คุณ... (อาจใช้เวลาสักครู่)</div>
      </div>
    );
  }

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

      {solved && (
        <div className="mb-6 bg-[#0B7A72] text-[#F2F4F1] rounded-xl px-5 py-4 flex items-center gap-3 font-bold">
          <Check className="w-6 h-6" />
          คุณแก้ด่านนี้สำเร็จแล้ว! กลับไปดูที่ Dashboard ได้เลย
        </div>
      )}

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

            {/* ไอคอนคำใบ้ — กดแล้วเด้งกล่องออกมา (โชว์เฉพาะคำใบ้ล่าสุด) */}
            {hintState && hintState.total > 0 && (
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setHintOpen((o) => !o)}
                  title="ขอคำใบ้"
                  className={`inline-flex items-center gap-1.5 text-xs font-bold cursor-pointer transition-colors ${
                    hintOpen
                      ? "text-[#FFB020]"
                      : "text-[#F2F4F1]/80 hover:text-[#FFB020]"
                  }`}
                >
                  <Lightbulb className="w-4 h-4" />
                  คำใบ้
                  {hintState.used > 0 && (
                    <span className="text-[#FFB020]">
                      {hintState.used}/{hintState.total}
                    </span>
                  )}
                </button>

                {hintOpen && (
                  <div className="absolute right-0 top-full mt-2 w-80 bg-[#1C1A16] border border-[#FFB020]/30 rounded-xl p-4 z-30 shadow-2xl text-left">
                    <div className="flex items-center justify-between gap-2 mb-2.5">
                      <div className="text-sm font-bold text-[#FFB020] flex items-center gap-1.5">
                        <Lightbulb className="w-4 h-4" />
                        คำใบ้ {hintState.used}/{hintState.total}
                      </div>
                      <button
                        type="button"
                        onClick={() => setHintOpen(false)}
                        className="text-[#F2F4F1]/50 hover:text-[#F2F4F1] cursor-pointer"
                        title="ปิด"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </div>

                    {/* กล่องข้อความคำใบ้ (โชว์เฉพาะอันล่าสุด) */}
                    {currentHint ? (
                      <div className="bg-[#31302E] rounded-lg px-3.5 py-3 text-sm font-bold text-[#F2F4F1] leading-relaxed min-h-[64px]">
                        {currentHint}
                      </div>
                    ) : (
                      <div className="text-xs font-bold text-[#F2F4F1]/50 py-3">
                        กดปุ่มด้านล่างเพื่อขอคำใบ้ขั้นแรก (เสีย 10 แต้ม)
                      </div>
                    )}

                    {hintErr && (
                      <div className="text-xs font-bold text-[#FFB020] mt-2">
                        {hintErr}
                      </div>
                    )}

                    {/* ปุ่มขอคำใบ้ถัดไป / ครบแล้ว */}
                    <div className="mt-3">
                      {hintState.used < hintState.total ? (
                        <button
                          type="button"
                          onClick={requestHint}
                          disabled={hintBusy}
                          className="w-full inline-flex items-center justify-center gap-2 bg-[#31302E] hover:bg-[#FFB020] hover:text-[#1C1A16] text-[#F2F4F1] font-bold text-xs py-2.5 px-4 rounded-lg transition-colors cursor-pointer disabled:opacity-60"
                        >
                          {hintBusy ? (
                            <Loader2 className="w-4 h-4 animate-spin" />
                          ) : (
                            <Lightbulb className="w-4 h-4" />
                          )}
                          {hintState.used === 0
                            ? `ขอคำใบ้ (−${hintState.cost} แต้ม)`
                            : `ขอคำใบ้ถัดไป (เหลือ ${
                                hintState.total - hintState.used
                              }) −${hintState.cost} แต้ม`}
                        </button>
                      ) : (
                        <div className="text-center text-xs font-bold text-[#F2F4F1]/50 py-1.5">
                          ขอคำใบ้ครบทุกขั้นแล้ว (−{hintState.used * hintState.cost}{" "}
                          แต้ม)
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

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
