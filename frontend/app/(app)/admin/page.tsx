"use client";

import { useState, useEffect, useCallback } from "react";
import { useRouter } from "next/navigation";
import {
  Plus,
  Pencil,
  Trash2,
  Save,
  X,
  Loader2,
  Shield,
} from "lucide-react";
import {
  apiLessons,
  apiAdminCreateLesson,
  apiAdminUpdateLesson,
  apiAdminDeleteLesson,
  isAdmin,
  isLoggedIn,
  type Lesson,
  type LessonInput,
} from "@/lib/api";

type FormState = LessonInput & { id: number | null };

const EMPTY: FormState = {
  id: null,
  slug: "",
  title: "",
  category: "",
  difficulty: "",
  what: "",
  why: "",
  how: "",
  payload: "",
  defend: "",
  challenge_id: "",
  sort_order: 0,
};

export default function AdminPage() {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [lessons, setLessons] = useState<Lesson[]>([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState<FormState | null>(null); // null = หน้ารายการ
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  // กัน route: ต้อง login + เป็น admin
  useEffect(() => {
    if (!isLoggedIn()) {
      router.replace("/login");
      return;
    }
    if (!isAdmin()) {
      router.replace("/dashboard");
      return;
    }
    setReady(true);
  }, [router]);

  const load = useCallback(() => {
    setLoading(true);
    apiLessons()
      .then((r) => setLessons(r.lessons))
      .catch((e) => setErr(e instanceof Error ? e.message : "โหลดไม่สำเร็จ"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (ready) load();
  }, [ready, load]);

  function startAdd() {
    setForm({ ...EMPTY });
    setMsg("");
    setErr("");
  }

  function startEdit(l: Lesson) {
    setForm({
      id: l.id,
      slug: l.slug,
      title: l.title,
      category: l.category,
      difficulty: l.difficulty,
      what: l.what,
      why: l.why,
      how: l.how.join("\n"),
      payload: l.payload,
      defend: l.defend,
      challenge_id: l.challenge_id ?? "",
      sort_order: l.sort_order,
    });
    setMsg("");
    setErr("");
  }

  function set<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((f) => (f ? { ...f, [key]: value } : f));
  }

  async function save() {
    if (!form) return;
    setSaving(true);
    setErr("");
    setMsg("");
    const { id, ...input } = form;
    try {
      if (id == null) await apiAdminCreateLesson(input);
      else await apiAdminUpdateLesson(id, input);
      setForm(null);
      setMsg("บันทึกบทเรียนแล้ว ✓");
      load();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "บันทึกไม่สำเร็จ");
    } finally {
      setSaving(false);
    }
  }

  async function remove(l: Lesson) {
    if (!confirm(`ลบบทเรียน "${l.title}" ?`)) return;
    try {
      await apiAdminDeleteLesson(l.id);
      setMsg("ลบแล้ว ✓");
      load();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "ลบไม่สำเร็จ");
    }
  }

  if (!ready) return null;

  return (
    <div className="max-w-[860px]">
      {/* Header */}
      <div className="mb-4">
        <div className="text-xs font-bold text-[#0B7A72] mb-0.5">
          root@mktlab:~$ sudo admin
        </div>
        <h1 className="text-4xl md:text-5xl font-bold text-[#842E2E] tracking-tight flex items-center gap-3">
          <Shield className="w-9 h-9 text-[#FFB020]" />
          ADMIN
        </h1>
        <p className="text-[#31302E] font-bold mt-2">
          จัดการบทเรียนในหน้า Learning Path — เพิ่ม / แก้ / ลบ ได้จากที่นี่
        </p>
      </div>

      {msg && (
        <div className="mb-4 text-sm font-bold text-[#0B7A72]">{msg}</div>
      )}
      {err && (
        <div className="mb-4 text-sm font-bold text-[#842E2E]">{err}</div>
      )}

      {/* ====== โหมดฟอร์ม (เพิ่ม/แก้) ====== */}
      {form ? (
        <div className="bg-[#31302E] text-[#F2F4F1] rounded-2xl p-6">
          <h2 className="text-xl font-bold mb-4">
            {form.id == null ? "เพิ่มบทเรียนใหม่" : "แก้ไขบทเรียน"}
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <Field label="slug (ชื่อสั้นไม่ซ้ำ เช่น sqli) *">
              <input
                className={inputCls}
                value={form.slug}
                onChange={(e) => set("slug", e.target.value)}
                placeholder="sqli"
              />
            </Field>
            <Field label="หมวด (category) *">
              <input
                className={inputCls}
                value={form.category}
                onChange={(e) => set("category", e.target.value)}
                placeholder="SQL Injection"
              />
            </Field>
            <Field label="ชื่อบทเรียน (title) *">
              <input
                className={inputCls}
                value={form.title}
                onChange={(e) => set("title", e.target.value)}
                placeholder="SQL Injection — หลอกฐานข้อมูล"
              />
            </Field>
            <Field label="ความยาก (เช่น ง่าย)">
              <input
                className={inputCls}
                value={form.difficulty}
                onChange={(e) => set("difficulty", e.target.value)}
                placeholder="ง่าย"
              />
            </Field>
            <Field label="ลิงก์ไป lab (challenge id — เว้นว่างได้)">
              <input
                className={inputCls}
                value={form.challenge_id}
                onChange={(e) => set("challenge_id", e.target.value)}
                placeholder="sqli-login"
              />
            </Field>
            <Field label="ลำดับการแสดง (เลขน้อยขึ้นก่อน)">
              <input
                type="number"
                className={inputCls}
                value={form.sort_order}
                onChange={(e) => set("sort_order", Number(e.target.value))}
              />
            </Field>
          </div>

          <Field label="มันคืออะไร (+ เปรียบเทียบ)">
            <textarea
              className={inputCls}
              rows={3}
              value={form.what}
              onChange={(e) => set("what", e.target.value)}
            />
          </Field>
          <Field label="ทำไมถึงเกิด">
            <textarea
              className={inputCls}
              rows={3}
              value={form.why}
              onChange={(e) => set("why", e.target.value)}
            />
          </Field>
          <Field label="วิธีทำ (1 ขั้นตอนต่อ 1 บรรทัด)">
            <textarea
              className={inputCls}
              rows={4}
              value={form.how}
              onChange={(e) => set("how", e.target.value)}
              placeholder={"หาช่องกรอก\nลองใส่ '\nใส่ payload"}
            />
          </Field>
          <Field label="ตัวอย่าง payload (เว้นว่างได้)">
            <textarea
              className={`${inputCls} font-mono`}
              rows={2}
              value={form.payload}
              onChange={(e) => set("payload", e.target.value)}
            />
          </Field>
          <Field label="ป้องกันยังไง">
            <textarea
              className={inputCls}
              rows={2}
              value={form.defend}
              onChange={(e) => set("defend", e.target.value)}
            />
          </Field>

          <div className="flex items-center gap-3 mt-4">
            <button
              type="button"
              onClick={save}
              disabled={saving}
              className="inline-flex items-center gap-2 bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-sm py-2.5 px-6 rounded-lg cursor-pointer disabled:opacity-60"
            >
              {saving ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Save className="w-4 h-4" />
              )}
              บันทึก
            </button>
            <button
              type="button"
              onClick={() => setForm(null)}
              className="inline-flex items-center gap-2 bg-[#1C1A16] text-[#F2F4F1] font-bold text-sm py-2.5 px-6 rounded-lg cursor-pointer"
            >
              <X className="w-4 h-4" />
              ยกเลิก
            </button>
          </div>
        </div>
      ) : (
        /* ====== โหมดรายการ ====== */
        <div>
          <button
            type="button"
            onClick={startAdd}
            className="inline-flex items-center gap-2 bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-sm py-2.5 px-6 rounded-lg cursor-pointer mb-5"
          >
            <Plus className="w-4 h-4" />
            เพิ่มบทเรียนใหม่
          </button>

          {loading ? (
            <div className="flex items-center gap-2 py-12 justify-center text-[#31302E] font-bold">
              <Loader2 className="w-5 h-5 animate-spin" />
              กำลังโหลด...
            </div>
          ) : lessons.length === 0 ? (
            <div className="py-12 text-center font-bold text-[#31302E]/70">
              ยังไม่มีบทเรียน — กด "เพิ่มบทเรียนใหม่"
            </div>
          ) : (
            <div className="flex flex-col gap-2">
              {lessons.map((l) => (
                <div
                  key={l.id}
                  className="bg-[#31302E] text-[#F2F4F1] rounded-xl p-4 flex items-center justify-between gap-4"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-[11px] font-bold px-2 py-0.5 rounded-md bg-[#1C1A16] text-[#FFB020]">
                        #{l.sort_order}
                      </span>
                      <span className="text-[11px] font-bold px-2 py-0.5 rounded-md bg-[#1C1A16] text-[#F2F4F1]/80">
                        {l.category}
                      </span>
                      <span className="text-xs text-[#F2F4F1]/50 font-mono">
                        {l.slug}
                      </span>
                    </div>
                    <div className="font-bold mt-1 truncate">{l.title}</div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      type="button"
                      onClick={() => startEdit(l)}
                      className="inline-flex items-center gap-1.5 bg-[#1C1A16] hover:bg-[#1C1A16]/70 text-[#F2F4F1] font-bold text-xs py-2 px-3 rounded-lg cursor-pointer"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                      แก้ไข
                    </button>
                    <button
                      type="button"
                      onClick={() => remove(l)}
                      className="inline-flex items-center gap-1.5 bg-[#842E2E] hover:bg-[#842E2E]/80 text-[#F2F4F1] font-bold text-xs py-2 px-3 rounded-lg cursor-pointer"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                      ลบ
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

const inputCls =
  "w-full bg-[#BEBEBE] text-[#1C1A16] rounded-md px-3 py-2 text-sm font-bold outline-none focus:ring-2 focus:ring-[#0B7A72]";

function Field({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <label className="block mb-3">
      <span className="block text-xs font-bold text-[#F2F4F1]/70 mb-1.5">
        {label}
      </span>
      {children}
    </label>
  );
}
