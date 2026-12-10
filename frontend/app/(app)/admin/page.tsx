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
  BookOpen,
  Target,
  AlertTriangle,
  CheckCircle2,
  Image as ImageIcon,
  Upload,
  FileCode,
  Hammer,
  Flag,
  Compass,
  Wrench,
} from "lucide-react";
import {
  apiLessons,
  apiAdminCreateLesson,
  apiAdminUpdateLesson,
  apiAdminDeleteLesson,
  apiAdminChallenges,
  apiAdminCreateChallenge,
  apiAdminUpdateChallenge,
  apiAdminDeleteChallenge,
  apiAdminUploadChallenge,
  apiAdminBuildStatus,
  apiAdminActivateChallenge,
  apiAdminRollbackChallenge,
  structuredToHtml,
  isAdmin,
  isLoggedIn,
  type Lesson,
  type LessonInput,
  type AdminChallenge,
  type ChallengeInput,
  apiAdminSetCover,
  apiAdminReorderChallenges,
  apiAdminReorderLessons,
  challengeCoverUrl,
  EMPTY_MISSION,
  type Mission,
} from "@/lib/api";
import CoverImage from "@/components/CoverImage";
import {
  useReorder,
  ReorderControls,
  reorderRowClass,
} from "@/components/Reorder";
import {
  fileToCardImage,
  getCustomCardImages,
  resolveChallengeImage,
  setCustomCardImage,
} from "@/lib/cardImages";
import RichTextEditor from "@/components/RichTextEditor";
import { joinCover, splitCover } from "@/lib/lessonCover";

// ==========================================================================
// หน้า Admin — มี 2 แท็บ: จัดการบทเรียน / จัดการคลังด่าน
// ==========================================================================

export default function AdminPage() {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [tab, setTab] = useState<"lessons" | "challenges">("lessons");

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
      </div>

      {/* แท็บเลือกว่าจะจัดการอะไร */}
      <div className="flex gap-2 mb-6">
        <TabButton
          active={tab === "lessons"}
          onClick={() => setTab("lessons")}
          icon={BookOpen}
          label="บทเรียน"
        />
        <TabButton
          active={tab === "challenges"}
          onClick={() => setTab("challenges")}
          icon={Target}
          label="คลังด่าน"
        />
      </div>

      {tab === "lessons" ? <LessonsManager /> : <ChallengesManager />}
    </div>
  );
}

function TabButton({
  active,
  onClick,
  icon: Icon,
  label,
}: {
  active: boolean;
  onClick: () => void;
  icon: typeof BookOpen;
  label: string;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`inline-flex items-center gap-2 font-bold text-sm py-2.5 px-5 rounded-lg cursor-pointer transition-colors ${
        active
          ? "bg-[#31302E] text-[#FFB020]"
          : "bg-[#BEBEBE] text-[#31302E] hover:bg-[#31302E]/10"
      }`}
    >
      <Icon className="w-4 h-4" />
      {label}
    </button>
  );
}

// ==========================================================================
// ส่วนจัดการบทเรียน (ย้ายมาจากของเดิม)
// ==========================================================================

// cover = รูปปกบทเรียน (data URL) — ตอนบันทึกจะถูกใส่ไว้ต้น body (ดู lib/lessonCover.ts)
type LessonFormState = LessonInput & { id: number | null; cover: string };

const EMPTY_LESSON: LessonFormState = {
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
  body: "",
  cover: "",
  challenge_id: "",
  sort_order: 0,
};

// สร้าง slug อัตโนมัติ (ผู้ใช้ไม่ต้องกรอกเอง) — ไม่ซ้ำกันด้วยเวลา
function autoSlug(): string {
  return "lesson-" + Date.now().toString(36);
}

// หมวดหลัก (ให้ตรงกับหน้า Challenges) — ใช้เป็นตัวเลือกเริ่มต้นของ dropdown เลือกหมวดบทเรียน
const LESSON_CATEGORY_LIST = [
  "SQL Injection",
  "XSS",
  "CSRF",
  "IDOR",
  "OS / Linux",
];

function LessonsManager() {
  const [lessons, setLessons] = useState<Lesson[]>([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState<LessonFormState | null>(null);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  // หมวดที่ด่าน (challenge) ใช้อยู่จริง — เอามาเป็นตัวเลือกหมวดของบทเรียน
  const [challengeCats, setChallengeCats] = useState<string[]>([]);

  const load = useCallback(() => {
    setLoading(true);
    apiLessons()
      .then((r) => setLessons(r.lessons))
      .catch((e) => setErr(e instanceof Error ? e.message : "โหลดไม่สำเร็จ"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // ดึงหมวดจากด่านทั้งหมด (ให้หมวดบทเรียนเลือกได้ตรงกับหมวดของ challenge)
  useEffect(() => {
    apiAdminChallenges()
      .then((r) => {
        const cats = Array.from(
          new Set(r.challenges.map((c) => c.category).filter(Boolean)),
        );
        setChallengeCats(cats);
      })
      .catch(() => {
        /* โหลดหมวดไม่ได้ก็ไม่เป็นไร ใช้หมวดหลักไปก่อน */
      });
  }, []);

  // รวมตัวเลือกหมวด: หมวดหลัก + หมวดจากด่าน + หมวดเดิมของบทที่กำลังแก้ (กันค่าหาย) — ไม่ซ้ำ
  const categoryOptions = Array.from(
    new Set(
      [
        ...LESSON_CATEGORY_LIST,
        ...challengeCats,
        ...(form?.category ? [form.category] : []),
      ].filter(Boolean),
    ),
  );

  // จัดลำดับบทเรียน (ลาก/ลูกศร) -> หน้า Learning Path เรียงตามนี้
  const reorder = useReorder({
    items: lessons,
    setItems: setLessons,
    save: (list) => apiAdminReorderLessons(list.map((l) => l.id)),
    onSaved: () => {
      setErr("");
      setMsg("บันทึกลำดับบทเรียนแล้ว ✓");
    },
    onError: (m) => {
      setMsg("");
      setErr(m);
    },
  });

  function startAdd() {
    setForm({ ...EMPTY_LESSON, slug: autoSlug() }); // ตั้ง slug ให้อัตโนมัติ
    setMsg("");
    setErr("");
  }

  function startEdit(l: Lesson) {
    // ใช้ body ถ้ามี; ถ้าว่าง (บทเก่าที่ยังไม่ย้าย) สังเคราะห์จากฟิลด์เดิม จะได้ไม่เสียเนื้อหา
    // แล้วแยกรูปปกออก เพื่อไม่ให้ไปโผล่ซ้อนในตัวแก้ไขเนื้อหา
    const { cover, rest } = splitCover(l.body || structuredToHtml(l));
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
      body: rest,
      cover,
      challenge_id: l.challenge_id ?? "",
      sort_order: l.sort_order,
    });
    setMsg("");
    setErr("");
  }

  function set<K extends keyof LessonFormState>(
    key: K,
    value: LessonFormState[K],
  ) {
    setForm((f) => (f ? { ...f, [key]: value } : f));
  }

  // อัปโหลดรูปปกจากเครื่อง -> ย่อ -> เก็บใน form (ยังไม่บันทึกจนกว่าจะกดปุ่มบันทึก)
  async function handleUploadCover(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = ""; // ให้เลือกไฟล์เดิมซ้ำได้
    if (!file) return;
    try {
      set("cover", await fileToCardImage(file));
      setErr("");
    } catch (error) {
      setErr(error instanceof Error ? error.message : "อัปโหลดรูปไม่สำเร็จ");
    }
  }

  async function save() {
    if (!form) return;
    setSaving(true);
    setErr("");
    setMsg("");
    const { id, cover, ...rest } = form;
    // รูปปกไปอยู่ต้น body ส่วน backend ไม่ต้องรู้จักช่องใหม่
    const input = { ...rest, body: joinCover(cover, rest.body) };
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

  return (
    <div>
      <p className="text-[#31302E] font-bold mb-4">
        จัดการบทเรียนในหน้า Learning Path — เพิ่ม / แก้ / ลบ ได้จากที่นี่
      </p>

      {msg && (
        <div className="mb-4 text-sm font-bold text-[#0B7A72]">{msg}</div>
      )}
      {err && (
        <div className="mb-4 text-sm font-bold text-[#842E2E]">{err}</div>
      )}

      {form ? (
        <div className="bg-[#31302E] text-[#F2F4F1] rounded-2xl p-6">
          <h2 className="text-xl font-bold mb-4">
            {form.id == null ? "เพิ่มบทเรียนใหม่" : "แก้ไขบทเรียน"}
          </h2>

          {/* ชื่อบทเรียน — ช่องเดียวใหญ่ๆ (ชื่อที่จะโชว์ในหน้า Learning Path) */}
          <input
            value={form.title}
            onChange={(e) => set("title", e.target.value)}
            placeholder="ชื่อบทเรียน..."
            className="w-full bg-transparent text-[#F2F4F1] text-2xl md:text-3xl font-bold outline-none mb-5 placeholder:text-[#F2F4F1]/30 border-b border-[#4a4843] focus:border-[#0B7A72] pb-2 transition-colors"
          />

          {/* หมวดหมู่ — เลือกจากหมวดเดียวกับด่าน (challenge) ใช้กรองในหน้า Learning Path */}
          <div className="max-w-[280px] mb-5">
            <Field label="หมวดหมู่ (category)">
              <select
                className={`${inputCls} cursor-pointer`}
                value={form.category}
                onChange={(e) => set("category", e.target.value)}
              >
                <option value="">— เลือกหมวดหมู่ —</option>
                {categoryOptions.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </Field>
          </div>

          {/* รูปปกบทเรียน: อัปโหลดจากเครื่องเท่านั้น (โชว์บนการ์ดในหน้า Learning Path และหัวบทความ) */}
          <div className="bg-[#1C1A16] rounded-xl p-4 mb-5">
            <div className="text-xs font-bold text-[#FFB020] mb-3 flex items-center gap-2">
              <ImageIcon className="w-4 h-4" />
              รูปปกบทเรียน
            </div>

            <div className="grid grid-cols-1 md:grid-cols-[1fr_180px] gap-4 items-center">
              <div className="flex flex-col gap-2.5">
                <div className="flex flex-wrap gap-2.5">
                  <label className="inline-flex items-center gap-2 text-xs font-bold text-[#F2F4F1] bg-[#31302E] hover:bg-[#0B7A72] px-3.5 py-2 rounded-lg cursor-pointer transition-colors focus-within:ring-2 focus-within:ring-[#FFB020]">
                    <ImageIcon className="w-4 h-4" />
                    {form.cover ? "เปลี่ยนรูปปก" : "เลือกรูปปกจากเครื่อง"}
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp"
                      onChange={handleUploadCover}
                      className="sr-only"
                    />
                  </label>

                  {form.cover && (
                    <button
                      type="button"
                      onClick={() => set("cover", "")}
                      className="inline-flex items-center gap-2 text-xs font-bold text-[#F2F4F1] bg-[#842E2E] hover:bg-[#842E2E]/80 px-3.5 py-2 rounded-lg cursor-pointer"
                    >
                      <Trash2 className="w-4 h-4" />
                      ลบรูปปก
                    </button>
                  )}
                </div>
                <p className="text-[11px] text-[#F2F4F1]/60">
                  รองรับ PNG / JPG / WebP — ระบบย่อรูปให้อัตโนมัติ
                  และแสดงเต็มรูปไม่ถูกตัด (ขอบที่เหลือเติมด้วยพื้นหลังเบลอจากรูปเดียวกัน)
                </p>
              </div>

              {/* ตัวอย่าง: สัดส่วนเดียวกับรูปบนการ์ดจริง */}
              <div className="w-full aspect-[149/117] rounded-lg overflow-hidden bg-[#31302E] border border-[#BEBEBE]/20 flex items-center justify-center">
                {form.cover ? (
                  <CoverImage src={form.cover} alt="ตัวอย่างรูปปกบทเรียน" />
                ) : (
                  <span className="text-[11px] font-bold text-[#F2F4F1]/40">
                    ยังไม่มีรูปปก
                  </span>
                )}
              </div>
            </div>
          </div>

          {/* เนื้อหาบทเรียนแบบ blog (WYSIWYG — พิมพ์แล้วเห็นผลเลย เลือกข้อความเพื่อจัดรูปแบบ) */}
          <Field label="เนื้อหาบทเรียน (เขียนแบบ blog — เลือกข้อความเพื่อจัดรูปแบบ / บรรทัดว่างกดปุ่ม + เพื่อแทรก)">
            <RichTextEditor
              value={form.body}
              onChange={(v) => set("body", v)}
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
              ยังไม่มีบทเรียน — กด &quot;เพิ่มบทเรียนใหม่&quot;
            </div>
          ) : (
            <div className="flex flex-col gap-2">
          <p className="mb-2 text-xs text-[#31302E]/70">
            จัดลำดับ: ลากแถว หรือกดลูกศร ↑↓ — บันทึกให้อัตโนมัติ · หน้า Learning Path เรียงตามลำดับนี้
          </p>
              {lessons.map((l, i) => (
                <div
                  key={l.id}
                  {...reorder.rowProps(i)}
                  className={`bg-[#31302E] text-[#F2F4F1] rounded-xl p-4 flex items-center gap-4 ${reorderRowClass}`}
                >
                  <ReorderControls
                    index={i}
                    total={lessons.length}
                    disabled={reorder.saving}
                    onMove={reorder.move}
                  />
                  <div className="min-w-0 flex-1">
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

// ==========================================================================
// ส่วนจัดการคลังด่าน (challenges) + เพิ่มการเลือกรูป/เปลี่ยนรูปการ์ด
// ==========================================================================

type ChallengeFormState = ChallengeInput & {
  isNew: boolean;
  cardImage: string; // รูปใหม่ที่เพิ่งเลือก (data URL) — ว่าง = ไม่ได้เลือกรูปใหม่
  coverVersion: string; // รูปที่มีอยู่แล้วบนเซิร์ฟเวอร์ (ว่าง = ไม่มี)
  coverChanged: boolean; // ผู้ใช้เปลี่ยน/ลบรูปไหม (true = ต้องส่งไปบันทึก)
};

function ChallengesManager() {
  const [items, setItems] = useState<AdminChallenge[]>([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState<ChallengeFormState | null>(null);
  const [saving, setSaving] = useState(false);
  const [migrating, setMigrating] = useState(false); // กำลังย้ายรูปเก่าขึ้นเซิร์ฟเวอร์
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = useCallback(() => {
    setLoading(true);
    apiAdminChallenges()
      .then((r) => setItems(r.challenges))
      .catch((e) => setErr(e instanceof Error ? e.message : "โหลดไม่สำเร็จ"))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // จัดลำดับด่าน (ลาก/ลูกศร) -> หน้า Challenges เรียงตามนี้
  const reorder = useReorder({
    items,
    setItems,
    save: (list) => apiAdminReorderChallenges(list.map((c) => c.id)),
    onSaved: () => {
      setErr("");
      setMsg("บันทึกลำดับด่านแล้ว ✓");
    },
    onError: (m) => {
      setMsg("");
      setErr(m);
    },
  });

  function startEdit(c: AdminChallenge) {
    setForm({
      isNew: false,
      id: c.id,
      title: c.title,
      category: c.category,
      difficulty: c.difficulty,
      description: c.description,
      available: c.available,
      sort_order: c.sort_order ?? 0,
      hints: c.hints ?? "",
      mission: { ...EMPTY_MISSION, ...(c.mission ?? {}) },
      cardImage: "",
      coverVersion: c.cover_version ?? "",
      coverChanged: false,
    });
    setMsg("");
    setErr("");
  }

  function set<K extends keyof ChallengeFormState>(
    key: K,
    value: ChallengeFormState[K],
  ) {
    setForm((f) => (f ? { ...f, [key]: value } : f));
  }

  // แก้ทีละช่องของการ์ด "วิธีเล่นด่านนี้"
  function setMission(key: keyof Mission, value: string) {
    setForm((f) => (f ? { ...f, mission: { ...f.mission, [key]: value } } : f));
  }

  async function handleUploadImage(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = ""; // ให้เลือกไฟล์เดิมซ้ำได้
    if (!file) return;
    try {
      const dataUrl = await fileToCardImage(file);
      setForm((f) =>
        f ? { ...f, cardImage: dataUrl, coverChanged: true } : f,
      );
      setErr("");
    } catch (error) {
      setErr(error instanceof Error ? error.message : "อัปโหลดรูปไม่สำเร็จ");
    }
  }

  async function save() {
    if (!form) return;
    setSaving(true);
    setErr("");
    setMsg("");
    // eslint-disable-next-line @typescript-eslint/no-unused-vars
    const { isNew, cardImage, coverVersion, coverChanged, ...input } = form;
    try {
      if (isNew) await apiAdminCreateChallenge(input);
      else await apiAdminUpdateChallenge(input.id, input);

      // บันทึกรูปปกขึ้นเซิร์ฟเวอร์ (เฉพาะตอนเปลี่ยน/ลบรูป) -> ผู้เล่นทุกคนเห็นรูปเดียวกัน
      if (coverChanged) {
        try {
          await apiAdminSetCover(input.id, cardImage);
        } catch (e) {
          setForm(null);
          setErr(
            "บันทึกด่านแล้ว แต่บันทึกรูปไม่สำเร็จ — " +
              (e instanceof Error ? e.message : "ลองเลือกรูปที่เล็กลง"),
          );
          load();
          return;
        }
      }

      setForm(null);
      setMsg(
        coverChanged ? "บันทึกด่านและรูปปกการ์ดแล้ว ✓" : "บันทึกด่านแล้ว ✓",
      );
      load();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "บันทึกไม่สำเร็จ");
    } finally {
      setSaving(false);
    }
  }

  async function remove(c: AdminChallenge) {
    if (!confirm(`ลบด่าน "${c.title}" ?`)) return;
    try {
      await apiAdminDeleteChallenge(c.id); // รูปปกใน DB ถูกลบไปพร้อมแถวของด่าน
      setMsg("ลบแล้ว ✓");
      load();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "ลบไม่สำเร็จ");
    }
  }

  // มีรูปปกอยู่ไหม (รูปใหม่ที่เพิ่งเลือก หรือรูปเดิมบนเซิร์ฟเวอร์ที่ยังไม่ได้ลบ)
  const hasCover =
    !!form && (!!form.cardImage || (!form.coverChanged && !!form.coverVersion));

  // รูปเก่าที่เคยเก็บใน localStorage ของเบราว์เซอร์นี้ (ก่อนย้ายมาเก็บใน DB)
  // เฉพาะด่านที่ยังไม่มีรูปบนเซิร์ฟเวอร์ -> ให้กดย้ายขึ้นเซิร์ฟเวอร์ได้ครั้งเดียว
  const legacyCovers = Object.entries(getCustomCardImages()).filter(
    ([id, url]) =>
      /^data:image\/(jpeg|png|webp);base64,/.test(url) &&
      items.some((c) => c.id === id && !c.cover_version),
  );

  async function migrateLegacyCovers() {
    setMigrating(true);
    setErr("");
    setMsg("");
    let ok = 0;
    for (const [id, url] of legacyCovers) {
      try {
        await apiAdminSetCover(id, url);
        setCustomCardImage(id, ""); // ย้ายแล้ว ลบสำเนาในเบราว์เซอร์
        ok++;
      } catch {
        /* ข้ามรูปที่อัปไม่ผ่าน */
      }
    }
    setMigrating(false);
    if (ok === legacyCovers.length)
      setMsg(`ย้ายรูปปก ${ok} รูปขึ้นเซิร์ฟเวอร์แล้ว ✓`);
    else
      setErr(
        `ย้ายได้ ${ok}/${legacyCovers.length} รูป — ที่เหลือลองอัปโหลดใหม่ในหน้าแก้ไขด่าน`,
      );
    load();
  }

  const warnNoCode =
    form &&
    form.available &&
    form.id.trim() !== "" &&
    !items.find((c) => c.id === form.id)?.playable &&
    form.isNew;

  return (
    <div>
      <p className="text-[#31302E] font-bold mb-4">
        จัดการคลังด่านในหน้า Challenges — เพิ่ม / แก้ / ลบ ได้จากที่นี่
      </p>

      {msg && (
        <div className="mb-4 text-sm font-bold text-[#0B7A72]">{msg}</div>
      )}
      {err && (
        <div className="mb-4 text-sm font-bold text-[#842E2E]">{err}</div>
      )}

      {/* พบรูปปกเก่าที่อยู่แค่ในเบราว์เซอร์นี้ -> ปุ่มย้ายขึ้นเซิร์ฟเวอร์ให้ทุกคนเห็น */}
      {!form && legacyCovers.length > 0 && (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#A9761A]/40 bg-[#FFB020]/10 px-4 py-3">
          <div className="text-sm text-[#31302E]">
            <span className="font-bold">
              พบรูปปกการ์ด {legacyCovers.length}{" "}
              รูปที่เคยตั้งไว้ในเบราว์เซอร์นี้
            </span>{" "}
            — ตอนนี้มีแค่คุณที่เห็น
            กดย้ายขึ้นเซิร์ฟเวอร์เพื่อให้ผู้เล่นทุกคนเห็น
          </div>
          <button
            type="button"
            onClick={migrateLegacyCovers}
            disabled={migrating}
            className="inline-flex items-center gap-2 text-xs font-bold text-[#F2F4F1] bg-[#0B7A72] hover:bg-[#0B7A72]/85 disabled:opacity-60 px-3.5 py-2 rounded-lg cursor-pointer"
          >
            <ImageIcon className="w-4 h-4" />
            {migrating ? "กำลังย้าย..." : "ย้ายรูปขึ้นเซิร์ฟเวอร์"}
          </button>
        </div>
      )}

      {form ? (
        <div className="bg-[#31302E] text-[#F2F4F1] rounded-2xl p-6">
          <h2 className="text-xl font-bold mb-4">
            {form.isNew ? "เพิ่มด่านใหม่" : `แก้ไขด่าน: ${form.id}`}
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <Field label="id (ชื่อโฟลเดอร์ lab — a-z 0-9 และ -) *">
              <input
                className={`${inputCls} font-mono disabled:opacity-50`}
                value={form.id}
                disabled={!form.isNew}
                onChange={(e) => set("id", e.target.value)}
                placeholder="csrf-transfer"
              />
            </Field>
            <Field label="หมวด (category) *">
              <input
                className={inputCls}
                value={form.category}
                onChange={(e) => set("category", e.target.value)}
                placeholder="CSRF"
              />
            </Field>
            <Field label="ชื่อด่าน (title) *">
              <input
                className={inputCls}
                value={form.title}
                onChange={(e) => set("title", e.target.value)}
                placeholder="โอนเงินข้ามเว็บ (CSRF)"
              />
            </Field>
            <Field label="ความยาก (1=ง่าย 2=กลาง 3=ยาก)">
              <select
                className={inputCls}
                value={form.difficulty}
                onChange={(e) => set("difficulty", Number(e.target.value))}
              >
                <option value={1}>1 — ง่าย</option>
                <option value={2}>2 — กลาง</option>
                <option value={3}>3 — ยาก</option>
              </select>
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

          {/* ส่วนตั้งค่ารูปปกการ์ด: อัปโหลดจากเครื่องเท่านั้น */}
          <div className="bg-[#1C1A16] rounded-xl p-4 mb-4">
            <div className="text-xs font-bold text-[#FFB020] mb-3 flex items-center gap-2">
              <ImageIcon className="w-4 h-4" />
              รูปปกการ์ดด่าน
            </div>

            <div className="grid grid-cols-1 md:grid-cols-[1fr_180px] gap-4 items-center">
              <div className="flex flex-col gap-2.5">
                <div className="flex flex-wrap gap-2.5">
                  <label className="inline-flex items-center gap-2 text-xs font-bold text-[#F2F4F1] bg-[#31302E] hover:bg-[#0B7A72] px-3.5 py-2 rounded-lg cursor-pointer transition-colors focus-within:ring-2 focus-within:ring-[#FFB020]">
                    <ImageIcon className="w-4 h-4" />
                    {hasCover ? "เปลี่ยนรูปจากเครื่อง" : "เลือกรูปจากเครื่อง"}
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp"
                      onChange={handleUploadImage}
                      className="sr-only"
                    />
                  </label>

                  {hasCover && (
                    <button
                      type="button"
                      onClick={() =>
                        setForm((f) =>
                          f ? { ...f, cardImage: "", coverChanged: true } : f,
                        )
                      }
                      className="inline-flex items-center gap-2 text-xs font-bold text-[#F2F4F1] bg-[#842E2E] hover:bg-[#842E2E]/80 px-3.5 py-2 rounded-lg cursor-pointer"
                    >
                      <Trash2 className="w-4 h-4" />
                      ลบรูป (ใช้รูปเริ่มต้น)
                    </button>
                  )}
                </div>
                <p className="text-[11px] text-[#F2F4F1]/60">
                  รองรับ PNG / JPG / WebP — ระบบย่อรูปให้อัตโนมัติ ·
                  เก็บบนเซิร์ฟเวอร์ ผู้เล่นทุกคนเห็นรูปเดียวกัน (มีผลหลังกด
                  &quot;บันทึก&quot;)
                </p>
              </div>

              {/* ตัวอย่างรูปปก */}
              <div className="w-full h-28 rounded-lg overflow-hidden bg-[#31302E] border border-[#BEBEBE]/20 flex items-center justify-center">
                <img
                  src={
                    form.cardImage ||
                    (!form.coverChanged && form.coverVersion
                      ? challengeCoverUrl(form.id, form.coverVersion)
                      : resolveChallengeImage({
                          id: form.id,
                          category: form.category,
                        }))
                  }
                  alt="ตัวอย่างรูปปกการ์ด"
                  className="w-full h-full object-cover"
                />
              </div>
            </div>
          </div>

          <Field label="คำอธิบายสั้นๆ (description)">
            <textarea
              className={inputCls}
              rows={2}
              value={form.description}
              onChange={(e) => set("description", e.target.value)}
            />
          </Field>

          <Field label="คำใบ้ (1 บรรทัด = 1 ขั้น, สูงสุด 3 — ผู้เล่นขอแล้วเสีย 10 แต้ม/ขั้น)">
            <textarea
              className={inputCls}
              rows={3}
              value={form.hints}
              onChange={(e) => set("hints", e.target.value)}
              placeholder={
                "ลองดูว่า input ถูกกรองไหม\nเครื่องหมาย ' ทำให้ query พัง\nลอง admin' -- ในช่อง username"
              }
            />
          </Field>

          {/* การ์ด "วิธีเล่นด่านนี้" บนหน้า lab */}
          <div className="mt-2 mb-1 rounded-xl border border-[#FFB020]/30 bg-[#1C1A16]/40 p-4">
            <div className="text-sm font-bold text-[#FFB020]">
              วิธีเล่นด่านนี้ (การ์ดบนหน้า lab)
            </div>
            <p className="text-[11px] text-[#F2F4F1]/60 mb-3">
              บอกว่าต้องทำอะไร เริ่มตรงไหน จบเมื่อไหร่ — แต่ไม่บอกวิธีเจาะ
              (นั่นคือหน้าที่ของคำใบ้) · ว่างทุกช่อง = การ์ดจะแสดงคำอธิบายสั้นๆ
              แทน
            </p>
            {(
              [
                [
                  "goal",
                  <Target key="goal" className="w-3.5 h-3.5 text-[#FFB020]" />,
                  "เป้าหมาย",
                  "เข้าสู่ระบบในชื่อ admin โดยไม่รู้รหัสผ่าน",
                ],
                [
                  "start",
                  <Compass
                    key="start"
                    className="w-3.5 h-3.5 text-[#FFB020]"
                  />,
                  "เริ่มจาก",
                  "ฟอร์ม Login — ลองกรอกค่าแปลกๆ แล้วสังเกตผล",
                ],
                [
                  "flag",
                  <Flag key="flag" className="w-3.5 h-3.5 text-[#FFB020]" />,
                  "Flag อยู่ที่",
                  "ข้อความต้อนรับหลังล็อกอินสำเร็จ",
                ],
                [
                  "tools",
                  <Wrench key="tools" className="w-3.5 h-3.5 text-[#FFB020]" />,
                  "เครื่องมือ",
                  "เบราว์เซอร์อย่างเดียวพอ",
                ],
              ] as [keyof Mission, React.ReactNode, string, string][]
            ).map(([key, icon, label, ph]) => (
              <Field
                key={key}
                label={
                  <span className="inline-flex items-center gap-1.5">
                    {icon}
                    {label}
                  </span>
                }
              >
                <input
                  className={inputCls}
                  value={form.mission[key]}
                  maxLength={500}
                  onChange={(e) => setMission(key, e.target.value)}
                  placeholder={ph}
                />
              </Field>
            ))}
          </div>

          <label className="flex items-center gap-2.5 mt-2 cursor-pointer select-none">
            <input
              type="checkbox"
              className="w-5 h-5 accent-[#0B7A72] cursor-pointer"
              checked={form.available}
              onChange={(e) => set("available", e.target.checked)}
            />
            <span className="text-sm font-bold text-[#F2F4F1]">
              เปิดให้เล่น (available) — โชว์ปุ่ม &quot;เริ่มเล่น&quot;
            </span>
          </label>

          {warnNoCode && (
            <div className="mt-3 text-sm bg-[#842E2E]/25 border border-[#842E2E]/50 rounded-lg p-3 text-[#F2F4F1] flex gap-2">
              <AlertTriangle className="w-5 h-5 text-[#FFB020] shrink-0" />
              <span>
                id นี้ยังไม่มีโค้ด lab — ตั้งเปิดให้เล่นได้ แต่ผู้เล่นจะกด
                &quot;เริ่มเล่น&quot; แล้ว error จนกว่าจะมีโค้ด + rebuild image
              </span>
            </div>
          )}

          <div className="flex items-center gap-3 mt-5">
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
        <div>
          {/* เพิ่มด่านแบบอัปโหลดสคริปต์ (build เข้า image) — ช่องทางเดียวในการเพิ่มด่าน */}
          <UploadChallengePanel onDone={load} />

          {loading ? (
            <div className="flex items-center gap-2 py-12 justify-center text-[#31302E] font-bold">
              <Loader2 className="w-5 h-5 animate-spin" />
              กำลังโหลด...
            </div>
          ) : items.length === 0 ? (
            <div className="py-12 text-center font-bold text-[#31302E]/70">
              ยังไม่มีด่าน — กด &quot;เพิ่มด่านใหม่&quot;
            </div>
          ) : (
            <div className="flex flex-col gap-2">
          <p className="mb-2 text-xs text-[#31302E]/70">
            จัดลำดับ: ลากแถว หรือกดลูกศร ↑↓ — บันทึกให้อัตโนมัติ · หน้า Challenges เรียงตามลำดับนี้
          </p>
              {items.map((c, i) => (
                <div
                  key={c.id}
                  {...reorder.rowProps(i)}
                  className={`bg-[#31302E] text-[#F2F4F1] rounded-xl p-4 flex items-center gap-4 ${reorderRowClass}`}
                >
                  <ReorderControls
                    index={i}
                    total={items.length}
                    disabled={reorder.saving}
                    onMove={reorder.move}
                  />
                  <div className="flex items-center gap-4 min-w-0 flex-1">
                    {/* รูปตัวอย่างด้านหน้ารายการในหน้า Admin */}
                    <div className="w-14 h-14 rounded-lg overflow-hidden bg-[#1C1A16] shrink-0">
                      <img
                        src={resolveChallengeImage(c)}
                        alt={c.title}
                        className="w-full h-full object-cover"
                      />
                    </div>

                    <div className="min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="text-[11px] font-bold px-2 py-0.5 rounded-md bg-[#1C1A16] text-[#FFB020]">
                          #{c.sort_order ?? 0}
                        </span>
                        <span className="text-[11px] font-bold px-2 py-0.5 rounded-md bg-[#1C1A16] text-[#F2F4F1]/80">
                          {c.category}
                        </span>
                        <span className="text-[11px] font-bold text-[#FFB020]">
                          ★{c.difficulty}
                        </span>
                        <span className="text-xs text-[#F2F4F1]/50 font-mono">
                          {c.id}
                        </span>
                      </div>
                      <div className="font-bold mt-1 truncate">{c.title}</div>
                      <div className="flex items-center gap-2 mt-1.5 flex-wrap">
                        {c.available ? (
                          <span className="inline-flex items-center gap-1 text-[11px] font-bold text-[#4ADE80]">
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            เปิดให้เล่น
                          </span>
                        ) : (
                          <span className="text-[11px] font-bold text-[#F2F4F1]/40">
                            ปิดอยู่
                          </span>
                        )}
                        {!c.playable && (
                          <span className="inline-flex items-center gap-1 text-[11px] font-bold text-[#FFB020] bg-[#842E2E]/40 px-2 py-0.5 rounded-md">
                            <AlertTriangle className="w-3 h-3" />
                            ยังไม่มีโค้ด lab
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      type="button"
                      onClick={() => startEdit(c)}
                      className="inline-flex items-center gap-1.5 bg-[#1C1A16] hover:bg-[#1C1A16]/70 text-[#F2F4F1] font-bold text-xs py-2 px-3 rounded-lg cursor-pointer"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                      แก้ไข
                    </button>
                    <button
                      type="button"
                      onClick={() => remove(c)}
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

// ==========================================================================
// เพิ่มด่านแบบอัปโหลดสคริปต์ (build เข้า image) + ติดตามสถานะ build
// ==========================================================================
function UploadChallengePanel({ onDone }: { onDone: () => void }) {
  const [open, setOpen] = useState(false);
  const [id, setId] = useState("");
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("");
  const [difficulty, setDifficulty] = useState(1);
  const [port, setPort] = useState("");
  const [description, setDescription] = useState("");
  const [hints, setHints] = useState("");
  const [mission, setMission] = useState<Mission>({ ...EMPTY_MISSION });
  const [appFile, setAppFile] = useState<File | null>(null);
  const [phase, setPhase] = useState<
    "idle" | "working" | "building" | "success" | "failed"
  >("idle");
  const [log, setLog] = useState<string[]>([]);
  const [err, setErr] = useState("");

  const busy = phase === "working" || phase === "building";

  function close() {
    setOpen(false);
    setId("");
    setTitle("");
    setCategory("");
    setDifficulty(1);
    setPort("");
    setDescription("");
    setHints("");
    setMission({ ...EMPTY_MISSION });
    setAppFile(null);
    setPhase("idle");
    setLog([]);
    setErr("");
  }

  async function poll(buildId: string, newId: string) {
    const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
    let fails = 0;
    for (let i = 0; i < 300; i++) {
      await sleep(3000);
      try {
        const s = await apiAdminBuildStatus(buildId);
        fails = 0;
        setLog(s.log_tail || []);
        if (s.status === "success") {
          try {
            await apiAdminActivateChallenge(newId);
          } catch {
            /* ด่าน build สำเร็จแล้ว แค่เปิดใช้งานพลาด — ไม่ critical */
          }
          setPhase("success");
          onDone();
          return;
        }
        if (s.status === "failed") {
          setErr(s.error || "build ล้มเหลว");
          try {
            await apiAdminRollbackChallenge(newId);
          } catch {
            /* rollback พลาด — ยังโชว์ log ให้ดูได้ */
          }
          setPhase("failed");
          return;
        }
      } catch {
        // ชั่วคราว (เช่น Lab Manager รีโหลด config ตอน build เสร็จ) — ลองใหม่
        if (++fails > 20) {
          setErr("ขาดการติดต่อ Lab Manager นานเกินไป");
          setPhase("failed");
          return;
        }
      }
    }
    setErr("build นานเกินไป (timeout)");
    setPhase("failed");
  }

  async function submit() {
    setErr("");
    if (!id.trim() || !title.trim()) {
      setErr("กรอก id และ ชื่อด่าน ให้ครบ");
      return;
    }
    if (!appFile) {
      setErr("แนบไฟล์ app.py ด้วย");
      return;
    }
    const form = new FormData();
    form.append("id", id.trim().toLowerCase());
    form.append("title", title.trim());
    form.append("category", category.trim());
    form.append("difficulty", String(difficulty));
    form.append("description", description);
    form.append("hints", hints);
    form.append("mission", JSON.stringify(mission));
    form.append("port", port);
    form.append("app_file", appFile);

    setPhase("working");
    setLog([]);
    let newId = "";
    let buildId = "";
    try {
      const r = await apiAdminUploadChallenge(form);
      newId = r.id;
      buildId = r.build_id;
    } catch (e) {
      setErr(e instanceof Error ? e.message : "อัปโหลดไม่สำเร็จ");
      setPhase("idle");
      return;
    }
    setPhase("building");
    await poll(buildId, newId);
  }

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="inline-flex items-center gap-2 bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-sm py-2.5 px-6 rounded-lg cursor-pointer mb-5"
      >
        <Upload className="w-4 h-4" />
        เพิ่มด่านใหม่ (อัปโหลดสคริปต์ + build)
      </button>
    );
  }

  return (
    <div className="bg-[#31302E] text-[#F2F4F1] rounded-2xl p-6 mb-5">
      <h2 className="text-xl font-bold mb-1 flex items-center gap-2">
        <Upload className="w-5 h-5 text-[#FFB020] inline" />
        เพิ่มด่านจากไฟล์ (อัปโหลดสคริปต์ → build เข้า image)
      </h2>

      {/* ฟอร์ม (ล็อกตอนกำลังทำงาน) */}
      <fieldset
        disabled={busy || phase === "success"}
        className="disabled:opacity-60"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
          <Field label="id (a-z 0-9 และ -) *">
            <input
              className={`${inputCls} font-mono`}
              value={id}
              onChange={(e) => setId(e.target.value)}
              placeholder="csrf-demo"
            />
          </Field>
          <Field label="ชื่อด่าน (title) *">
            <input
              className={inputCls}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="โอนเงินข้ามเว็บ (CSRF)"
            />
          </Field>
          <Field label="หมวด (category)">
            <input
              className={inputCls}
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              placeholder="CSRF"
            />
          </Field>
          <Field label="ความยาก">
            <select
              className={inputCls}
              value={difficulty}
              onChange={(e) => setDifficulty(Number(e.target.value))}
            >
              <option value={1}>1 — ง่าย</option>
              <option value={2}>2 — กลาง</option>
              <option value={3}>3 — ยาก</option>
            </select>
          </Field>
          <Field label="port ภายในที่เว็บรัน (เว้นว่าง = ให้ระบบเลือก)">
            <input
              type="number"
              className={inputCls}
              value={port}
              onChange={(e) => setPort(e.target.value)}
              placeholder="เช่น 5005"
            />
          </Field>
          <Field label="คำอธิบายสั้นๆ">
            <input
              className={inputCls}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </Field>
        </div>

        <Field label="คำใบ้ (1 บรรทัด = 1 ขั้น, สูงสุด 3 — ผู้เล่นขอแล้วเสีย 10 แต้ม/ขั้น)">
          <textarea
            className={inputCls}
            rows={3}
            value={hints}
            onChange={(e) => setHints(e.target.value)}
            placeholder={"คำใบ้ขั้นที่ 1\nคำใบ้ขั้นที่ 2\nคำใบ้ขั้นที่ 3"}
          />
        </Field>

        {/* การ์ด "วิธีเล่นด่านนี้" — ผู้เล่นเห็นบนหน้า lab */}
        <div className="rounded-xl border border-[#FFB020]/30 bg-[#1C1A16] p-4 mb-4">
          <h3 className="text-sm font-bold text-[#FFB020] mb-0.5">
            วิธีเล่นด่านนี้ (การ์ดบนหน้า lab)
          </h3>
          <p className="text-[11px] text-[#F2F4F1]/60 mb-3">
            บอกว่าต้องทำอะไร เริ่มตรงไหน จบเมื่อไหร่ — แต่ไม่บอกวิธีเจาะ
            (นั่นคือหน้าที่ของคำใบ้) · ว่างทุกช่อง = การ์ดจะแสดงคำอธิบายสั้นๆ แทน
          </p>
          {(
            [
              ["goal", "เป้าหมาย", "เข้าสู่ระบบในชื่อ admin โดยไม่รู้รหัสผ่าน"],
              ["start", "เริ่มจาก", "ฟอร์ม Login — ลองกรอกค่าแปลกๆ แล้วสังเกตผล"],
              ["flag", "Flag อยู่ที่", "ข้อความต้อนรับหลังล็อกอินสำเร็จ"],
              ["tools", "เครื่องมือ", "เบราว์เซอร์อย่างเดียวพอ"],
            ] as [keyof Mission, string, string][]
          ).map(([key, label, ph]) => (
            <Field key={key} label={label}>
              <input
                className={inputCls}
                value={mission[key]}
                maxLength={500}
                onChange={(e) =>
                  setMission((m) => ({ ...m, [key]: e.target.value }))
                }
                placeholder={ph}
              />
            </Field>
          ))}
        </div>

        {/* อัปโหลดไฟล์ app.py */}
        <div className="mb-2">
          <label className="flex flex-col gap-1.5">
            <span className="text-xs font-bold text-[#F2F4F1]/70">
              ไฟล์ app.py *
            </span>
            <span className="inline-flex items-center gap-2 bg-[#1C1A16] hover:bg-[#1C1A16]/70 px-3.5 py-2.5 rounded-lg cursor-pointer text-xs font-bold">
              <FileCode className="w-4 h-4 text-[#FFB020]" />
              {appFile ? appFile.name : "เลือกไฟล์ app.py"}
              <input
                type="file"
                accept=".py,text/x-python"
                onChange={(e) => setAppFile(e.target.files?.[0] || null)}
                className="sr-only"
              />
            </span>
          </label>
        </div>
      </fieldset>

      {/* สถานะ */}
      {err && (
        <div className="mb-3 text-sm font-bold text-[#FFB020] bg-[#842E2E]/30 rounded-lg p-3">
          {err}
        </div>
      )}
      {phase === "building" && (
        <div className="mb-3 text-sm font-bold text-[#FFB020] flex items-center gap-2">
          <Hammer className="w-4 h-4 animate-pulse" />
          กำลัง build image... (หลายนาที — เปิดหน้านี้ค้างไว้)
        </div>
      )}
      {phase === "success" && (
        <div className="mb-3 text-sm font-bold text-[#4ADE80] flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" />
          build สำเร็จ — เปิดให้เล่นแล้ว ✓
        </div>
      )}
      {phase === "failed" && (
        <div className="mb-3 text-sm font-bold text-[#842E2E] bg-[#842E2E]/20 rounded-lg p-3">
          ❌ build ล้มเหลว — ถอดด่านออกให้แล้ว (ระบบกลับมาปกติ)
        </div>
      )}

      {/* log ของ build */}
      {log.length > 0 && (
        <pre className="mb-4 max-h-48 overflow-y-auto bg-[#1C1A16] text-[#0B7A72] text-[11px] font-mono rounded-lg p-3 whitespace-pre-wrap">
          {log.join("\n")}
        </pre>
      )}

      {/* ปุ่ม */}
      <div className="flex items-center gap-3">
        {phase !== "success" && (
          <button
            type="button"
            onClick={submit}
            disabled={busy}
            className="inline-flex items-center gap-2 bg-[#0B7A72] hover:bg-[#0B7A72]/90 text-[#F2F4F1] font-bold text-sm py-2.5 px-6 rounded-lg cursor-pointer disabled:opacity-60"
          >
            {busy ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Upload className="w-4 h-4" />
            )}
            {phase === "building" ? "กำลัง build..." : "อัปโหลด + build"}
          </button>
        )}
        <button
          type="button"
          onClick={close}
          disabled={busy}
          className="inline-flex items-center gap-2 bg-[#1C1A16] text-[#F2F4F1] font-bold text-sm py-2.5 px-6 rounded-lg cursor-pointer disabled:opacity-40"
        >
          <X className="w-4 h-4" />
          {phase === "success" ? "ปิด" : "ยกเลิก"}
        </button>
      </div>
    </div>
  );
}

// ==========================================================================
// ตัวช่วยที่ใช้ร่วมกัน
// ==========================================================================

const inputCls =
  "w-full bg-[#BEBEBE] text-[#1C1A16] rounded-md px-3 py-2 text-sm font-bold outline-none focus:ring-2 focus:ring-[#0B7A72]";

function Field({
  label,
  children,
}: {
  label: React.ReactNode;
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
