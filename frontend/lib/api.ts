// ==========================================================================
// lib/api.ts — ตัวกลางเรียก Backend (ไฟล์เดียว ใช้ร่วมกันทุกหน้า)
//
// ทุกหน้าที่ต้องคุยกับ backend ให้ import จากไฟล์นี้ ไม่ต้องเขียน fetch เอง
// จะได้แก้ที่เดียว (เช่นเปลี่ยน URL, เปลี่ยนวิธีเก็บ token) แล้วมีผลทั้งเว็บ
//
// backend ที่คุยด้วย = Platform backend (พอร์ต 8001)
// ดู endpoint ทั้งหมดได้ที่ docs/API-CONTRACT.md
// ==========================================================================

// URL ของ backend — ตอน dev ชี้ไป localhost:8001
// ถ้าขึ้น server จริง แค่ตั้งค่า NEXT_PUBLIC_API_URL ใน .env ก็เปลี่ยนตามได้เลย
const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8001";

// ชื่อ key ที่ใช้เก็บ token / ข้อมูล user ใน localStorage ของ browser
const TOKEN_KEY = "mktlab_token";
const USER_KEY = "mktlab_user";

// --------------------------------------------------------------------------
// จัดการ token (JWT) — เก็บ/อ่าน/ลบ ใน localStorage ของ browser
// --------------------------------------------------------------------------

/** เก็บ token หลัง login/register สำเร็จ */
export function saveToken(token: string) {
  if (typeof window !== "undefined") {
    localStorage.setItem(TOKEN_KEY, token);
  }
}

/** อ่าน token ที่เก็บไว้ (null = ยังไม่ login) */
export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

/** ลบ token + ข้อมูล user (ใช้ตอน logout) */
export function clearToken() {
  if (typeof window !== "undefined") {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }
}

/** เช็คว่า login อยู่ไหม (มี token หรือยัง) */
export function isLoggedIn(): boolean {
  return getToken() !== null;
}

/** เก็บข้อมูล user หลัง login/register (ไว้ให้ frontend เช็ค is_admin ฯลฯ) */
export function saveUser(user: User) {
  if (typeof window !== "undefined") {
    try {
      localStorage.setItem(USER_KEY, JSON.stringify(user));
    } catch {
      /* ignore */
    }
  }
}

/** อ่านข้อมูล user ที่เก็บไว้ (null ถ้ายังไม่ login) */
export function getUser(): User | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as User) : null;
  } catch {
    return null;
  }
}

/** เช็คว่า user ปัจจุบันเป็น admin ไหม */
export function isAdmin(): boolean {
  return getUser()?.is_admin === true;
}

// --------------------------------------------------------------------------
// ตัวช่วยยิง request — รวมการแนบ token + แปลง error ของ backend ให้เป็นข้อความ
// --------------------------------------------------------------------------

type ApiOptions = {
  method?: string;
  body?: unknown;
  auth?: boolean; // true = แนบ token ไปด้วย (สำหรับ endpoint ที่ต้อง login)
};

async function apiFetch<T>(path: string, opts: ApiOptions = {}): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };

  // ถ้าเป็น endpoint ที่ต้อง login -> แนบ token ใน header
  if (opts.auth) {
    const token = getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      method: opts.method ?? "GET",
      headers,
      body: opts.body ? JSON.stringify(opts.body) : undefined,
    });
  } catch {
    // ต่อ backend ไม่ติดเลย (เช่นลืมเปิด backend, ผิดพอร์ต)
    throw new Error("เชื่อมต่อเซิร์ฟเวอร์ไม่ได้ (backend เปิดอยู่ไหม?)");
  }

  // อ่าน JSON (เผื่อ body ว่างก็ไม่ให้พัง)
  const data = await res.json().catch(() => ({}));

  // backend ตอบ error (เช่น 400/401/409) -> โยนข้อความจาก backend ออกไป
  if (!res.ok) {
    const msg =
      (data as { error?: string; message?: string }).error ||
      (data as { message?: string }).message ||
      "เกิดข้อผิดพลาด ลองใหม่อีกครั้ง";
    throw new Error(msg);
  }

  return data as T;
}

// --------------------------------------------------------------------------
// ชนิดข้อมูลที่ backend ส่งกลับ (ให้ TypeScript ช่วยเช็ค)
// --------------------------------------------------------------------------

export type User = {
  id: number;
  username: string;
  email: string;
  is_admin?: boolean;
  created_at?: string;
  last_login_at?: string | null;
  display_name?: string; // ชื่อที่โชว์ (แก้ได้) — ต่างจาก username ที่ใช้ login
  avatar?: string | null; // รูปโปรไฟล์ (data URL) หรือ null = ใช้รูป default
};

// บทเรียนในหน้า Learning Path (มาจาก backend /lessons)
export type Lesson = {
  id: number;
  slug: string;
  title: string;
  category: string;
  difficulty: string;
  what: string;
  why: string;
  how: string[];
  payload: string;
  defend: string;
  body: string; // เนื้อหาบทเรียนแบบ Markdown (ตัวหลักใหม่)
  challenge_id: string | null;
  sort_order: number;
};

export type AuthResponse = {
  message: string;
  token: string;
  user: User;
};

export type DashboardData = {
  user: { username: string; display_name?: string; avatar?: string | null };
  stats: {
    solved_count: number;
    categories_cleared: number;
    categories_total: number;
    last_active: string | null;
    streak_days: number;
    total_score?: number;
  };
  recent_challenges: {
    id: string;
    title: string;
    description: string;
    category: string;
    cover_version?: string;
    solved_at: string | null;
  }[];
  saved_challenges: unknown[];
};

export type ChallengeMeta = {
  id: string;
  title: string;
  category: string;
  difficulty: number;
  description: string;
  available: boolean;
  cover_version?: string; // เวอร์ชันรูปปกที่ admin อัปโหลด (ว่าง = ใช้รูปเริ่มต้น)
  mission?: Mission | null; // การ์ด "วิธีเล่นด่านนี้" (null = ยังไม่ได้เขียน)
  solved?: boolean; // true = user คนนี้เคยแก้ด่านนี้สำเร็จแล้ว (backend เติมให้ตอนล็อกอิน)
};

/** การ์ด "วิธีเล่นด่านนี้" บนหน้า lab — บอกว่าต้องทำอะไร (ไม่บอกว่าทำยังไง = หน้าที่ของคำใบ้) */
export type Mission = {
  goal: string; // เป้าหมายของด่าน
  start: string; // ควรเริ่มดูตรงไหน
  flag: string; // flag อยู่ที่ไหน / ได้มาตอนไหน
  tools: string; // ใช้เครื่องมืออะไร
};

export const EMPTY_MISSION: Mission = { goal: "", start: "", flag: "", tools: "" };

/** URL รูปปกการ์ดที่เก็บบนเซิร์ฟเวอร์ (ทุกคนเห็นรูปเดียวกัน) — ?v= ทำให้เปลี่ยนรูปแล้วเห็นทันที */
export function challengeCoverUrl(id: string, version: string): string {
  return `${API_URL}/challenges/${encodeURIComponent(id)}/cover?v=${encodeURIComponent(version)}`;
}

// ข้อมูลเชื่อมต่อ lab ที่ backend ส่งกลับตอนกด "เริ่มเล่น"
export type LabConnection = {
  challenge_id: string;
  container_id: string;
  host: string;
  ports: { web?: number; ssh?: number; term?: number };
  web_url: string | null;
  term_url: string | null;
  ssh_user: string | null;
  ssh_password: string | null;
};

export type FlagResult = {
  correct: boolean;
  message?: string;
  points?: number;
};

// --------------------------------------------------------------------------
// ฟังก์ชันเรียก API แต่ละอัน (หน้าเว็บเรียกพวกนี้)
// --------------------------------------------------------------------------

/** POST /auth/login — เข้าสู่ระบบ (username หรือ email ก็ได้) */
export async function apiLogin(
  username: string,
  password: string
): Promise<AuthResponse> {
  const data = await apiFetch<AuthResponse>("/auth/login", {
    method: "POST",
    body: { username, password },
  });
  saveToken(data.token); // login ผ่าน -> เก็บ token ให้อัตโนมัติ
  saveUser(data.user); // เก็บข้อมูล user (รวม is_admin)
  return data;
}

/** POST /auth/register — สมัครสมาชิก */
export async function apiRegister(
  username: string,
  email: string,
  password: string
): Promise<AuthResponse> {
  const data = await apiFetch<AuthResponse>("/auth/register", {
    method: "POST",
    body: { username, email, password },
  });
  saveToken(data.token); // สมัครผ่าน -> login ให้เลย (เก็บ token)
  saveUser(data.user); // เก็บข้อมูล user
  return data;
}

/** GET /auth/me — เช็คว่า token ยังใช้ได้ + ดึงข้อมูล user ปัจจุบัน */
export async function apiMe(): Promise<{ user: User }> {
  return apiFetch<{ user: User }>("/auth/me", { auth: true });
}

/** PUT /auth/profile — แก้ชื่อที่โชว์ / รูปโปรไฟล์ (ส่งเฉพาะ field ที่อยากแก้) */
export async function apiUpdateProfile(input: {
  display_name?: string;
  avatar?: string | null;
}): Promise<{ message: string; user: User }> {
  const res = await apiFetch<{ message: string; user: User }>("/auth/profile", {
    method: "PUT",
    auth: true,
    body: input,
  });
  // sync ข้อมูล user ใน localStorage ให้ navbar/dashboard อัปเดตตาม
  const cur = getUser();
  if (cur) saveUser({ ...cur, ...res.user });
  return res;
}

/** POST /auth/change-password — เปลี่ยนรหัสผ่าน (ต้องรู้รหัสปัจจุบัน) */
export async function apiChangePassword(
  currentPassword: string,
  newPassword: string
): Promise<{ message: string }> {
  return apiFetch<{ message: string }>("/auth/change-password", {
    method: "POST",
    auth: true,
    body: { current_password: currentPassword, new_password: newPassword },
  });
}

/** GET /dashboard — ข้อมูลสรุปหน้า dashboard (ต้อง login) */
export async function apiDashboard(): Promise<DashboardData> {
  return apiFetch<DashboardData>("/dashboard", { auth: true });
}

/** GET /challenges — รายการ challenge ทั้งหมด
 *  แนบ token ไปด้วย (auth: true) เพื่อให้ backend เติม solved=true/false ให้แต่ละด่าน
 *  (ยังเปิดดูได้โดยไม่ login — แค่จะไม่มีสถานะ "ผ่านแล้ว") */
export async function apiChallenges(): Promise<{ challenges: ChallengeMeta[] }> {
  return apiFetch<{ challenges: ChallengeMeta[] }>("/challenges", { auth: true });
}

/** POST /challenges/:id/start — เริ่มเล่น (สร้าง lab) คืนข้อมูลเชื่อมต่อ (ต้อง login) */
export async function apiStartLab(
  challengeId: string
): Promise<LabConnection> {
  return apiFetch<LabConnection>(`/challenges/${challengeId}/start`, {
    method: "POST",
    auth: true,
  });
}

/** POST /challenges/:id/submit-flag — ส่ง flag ไปตรวจ (ต้อง login) */
export async function apiSubmitFlag(
  challengeId: string,
  containerId: string,
  flag: string
): Promise<FlagResult> {
  return apiFetch<FlagResult>(`/challenges/${challengeId}/submit-flag`, {
    method: "POST",
    auth: true,
    body: { container_id: containerId, flag },
  });
}

/** POST /labs/:containerId/stop — จบ lab (ต้อง login) */
export async function apiStopLab(
  containerId: string
): Promise<{ status: string }> {
  return apiFetch<{ status: string }>(`/labs/${containerId}/stop`, {
    method: "POST",
    auth: true,
  });
}

// --------------------------------------------------------------------------
// คำใบ้ (hint) — เผยทีละขั้น, ขอแล้วลดแต้มตอนแก้สำเร็จ (ขั้นละ -10)
// --------------------------------------------------------------------------
export type HintState = {
  total: number; // ด่านนี้มีคำใบ้กี่ขั้น
  used: number; // ขอไปแล้วกี่ขั้น
  cost: number; // ขั้นละกี่แต้ม (10)
  revealed: string[]; // คำใบ้ที่ปลดล็อกแล้ว
};

/** GET /challenges/:id/hints — สถานะคำใบ้ของด่านนี้ (ต้อง login) */
export async function apiHintState(challengeId: string): Promise<HintState> {
  return apiFetch<HintState>(`/challenges/${challengeId}/hints`, { auth: true });
}

/** POST /challenges/:id/hints/next — ขอคำใบ้ขั้นถัดไป (ต้อง login) */
export async function apiHintNext(
  challengeId: string
): Promise<{ total: number; used: number; cost: number; hint: string }> {
  return apiFetch(`/challenges/${challengeId}/hints/next`, {
    method: "POST",
    auth: true,
  });
}

// --------------------------------------------------------------------------
// Pre-lab gate — คำถามก่อนเข้า lab (สุ่มคำถาม ตอบถูกค่อยเข้า)
// --------------------------------------------------------------------------

// คำถามที่ backend ส่งมา (ไม่มีเฉลย); choices มีเฉพาะ type === "choice"
// ตัวเลือกถูกสลับตำแหน่งมาแล้ว แต่ละตัวมี key = index เดิม (ส่ง key กลับไปตรวจ)
export type PrelabChoice = { key: number; text: string };
export type PrelabQuestion = {
  id: string;
  type: "choice" | "command";
  prompt: string;
  choices?: PrelabChoice[];
};

/** GET /challenges/:id/prelab — สุ่มคำถาม 1 ข้อ (null = ด่านนี้ไม่มีคำถาม ข้ามได้) */
export async function apiPrelabQuestion(
  challengeId: string
): Promise<{ question: PrelabQuestion | null }> {
  return apiFetch<{ question: PrelabQuestion | null }>(
    `/challenges/${challengeId}/prelab`,
    { auth: true }
  );
}

/** POST /challenges/:id/prelab/verify — ตรวจคำตอบ (choice ส่ง index, command ส่ง string) */
export async function apiPrelabVerify(
  challengeId: string,
  questionId: string,
  answer: number | string
): Promise<{ correct: boolean; hint?: string }> {
  return apiFetch<{ correct: boolean; hint?: string }>(
    `/challenges/${challengeId}/prelab/verify`,
    {
      method: "POST",
      auth: true,
      body: { question_id: questionId, answer },
    }
  );
}

// --------------------------------------------------------------------------
// Lessons (Learning Path) + Admin CRUD
// --------------------------------------------------------------------------

// ข้อมูลที่ฟอร์ม admin ส่งไปสร้าง/แก้บทเรียน
// body = เนื้อหา HTML จาก editor (ตัวหลัก) — ฟิลด์ what/why/how/... ส่งว่างไปได้ (ของเดิมไว้ backward-compat)
export type LessonInput = {
  slug: string;
  title: string;
  category: string;
  difficulty: string;
  what: string;
  why: string;
  how: string;
  payload: string;
  defend: string;
  body: string;
  challenge_id: string;
  sort_order: number;
};

/** escape อักขระพิเศษของ HTML กัน inject ตอนสร้างเนื้อหา */
function esc(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

/**
 * สังเคราะห์ HTML จากฟิลด์เก่า (what/why/how/payload/defend)
 * ใช้ตอนเปิดแก้บทเรียนเก่าที่ยังไม่มี body — จะได้ไม่เสียเนื้อหาเดิม
 * (หัวข้อตรงกับ backend: lessons.structured_to_html)
 */
export function structuredToHtml(l: {
  what?: string;
  why?: string;
  how?: string[];
  payload?: string;
  defend?: string;
}): string {
  const parts: string[] = [];
  const para = (t: string) =>
    "<p>" + esc(t.trim()).replace(/\n/g, "<br>") + "</p>";

  const what = (l.what || "").trim();
  const why = (l.why || "").trim();
  const steps = (l.how || []).filter((s) => s.trim());
  const payload = (l.payload || "").trim();
  const defend = (l.defend || "").trim();

  if (what) parts.push(para(what));
  if (why) parts.push("<h2>ทำไมถึงเกิดช่องโหว่นี้</h2>", para(why));
  if (steps.length)
    parts.push(
      "<h2>วิธีลงมือทำ</h2>",
      "<ol>" + steps.map((s) => "<li>" + esc(s) + "</li>").join("") + "</ol>",
    );
  if (payload)
    parts.push(
      "<h2>ตัวอย่าง payload</h2>",
      "<pre><code>" + esc(payload) + "</code></pre>",
    );
  if (defend) parts.push("<h2>ป้องกันยังไง</h2>", para(defend));

  return parts.join("");
}

/** GET /lessons — บทเรียนทั้งหมด (ไม่ต้อง login) */
export async function apiLessons(): Promise<{ lessons: Lesson[] }> {
  return apiFetch<{ lessons: Lesson[] }>("/lessons");
}

/** POST /admin/lessons — เพิ่มบทเรียน (ต้องเป็น admin) */
export async function apiAdminCreateLesson(
  input: LessonInput
): Promise<{ message: string; id: number }> {
  return apiFetch<{ message: string; id: number }>("/admin/lessons", {
    method: "POST",
    auth: true,
    body: input,
  });
}

/** PUT /admin/lessons/:id — แก้บทเรียน (ต้องเป็น admin) */
export async function apiAdminUpdateLesson(
  id: number,
  input: LessonInput
): Promise<{ message: string }> {
  return apiFetch<{ message: string }>(`/admin/lessons/${id}`, {
    method: "PUT",
    auth: true,
    body: input,
  });
}

/** DELETE /admin/lessons/:id — ลบบทเรียน (ต้องเป็น admin) */
export async function apiAdminDeleteLesson(
  id: number
): Promise<{ message: string }> {
  return apiFetch<{ message: string }>(`/admin/lessons/${id}`, {
    method: "DELETE",
    auth: true,
  });
}

// --------------------------------------------------------------------------
// Admin: จัดการคลังด่าน (challenges)
// --------------------------------------------------------------------------

// ด่านในมุมมอง admin (เพิ่ม playable = มีโค้ด lab จริงไหม)
export type AdminChallenge = ChallengeMeta & {
  sort_order?: number;
  playable: boolean;
  hints?: string;
};

// ข้อมูลที่ฟอร์ม admin ส่งไปสร้าง/แก้ด่าน
export type ChallengeInput = {
  id: string;
  title: string;
  category: string;
  difficulty: number;
  description: string;
  available: boolean;
  sort_order: number;
  hints: string; // คำใบ้ 1 บรรทัด/ขั้น (สูงสุด 3)
  mission: Mission; // การ์ด "วิธีเล่นด่านนี้" (ว่างทุกช่อง = ไม่มีการ์ด ใช้คำอธิบายด่านแทน)
};

/** GET /admin/challenges — คลังด่านทั้งหมด (ต้องเป็น admin) */
export async function apiAdminChallenges(): Promise<{
  challenges: AdminChallenge[];
}> {
  return apiFetch<{ challenges: AdminChallenge[] }>("/admin/challenges", {
    auth: true,
  });
}

/** POST /admin/challenges — เพิ่มด่าน (ต้องเป็น admin) */
export async function apiAdminCreateChallenge(
  input: ChallengeInput
): Promise<{ message: string; id: string }> {
  return apiFetch<{ message: string; id: string }>("/admin/challenges", {
    method: "POST",
    auth: true,
    body: input,
  });
}

/** PUT /admin/challenges/:id — แก้ด่าน (ต้องเป็น admin) */
export async function apiAdminUpdateChallenge(
  id: string,
  input: ChallengeInput
): Promise<{ message: string }> {
  return apiFetch<{ message: string }>(`/admin/challenges/${id}`, {
    method: "PUT",
    auth: true,
    body: input,
  });
}

/** PUT /admin/reorder/challenges — บันทึกลำดับด่านใหม่ทั้งหมด (ต้องเป็น admin) */
export async function apiAdminReorderChallenges(
  ids: string[]
): Promise<{ message: string }> {
  return apiFetch<{ message: string }>("/admin/reorder/challenges", {
    method: "PUT",
    auth: true,
    body: { ids },
  });
}

/** PUT /admin/reorder/lessons — บันทึกลำดับบทเรียนใหม่ทั้งหมด (ต้องเป็น admin) */
export async function apiAdminReorderLessons(
  ids: number[]
): Promise<{ message: string }> {
  return apiFetch<{ message: string }>("/admin/reorder/lessons", {
    method: "PUT",
    auth: true,
    body: { ids },
  });
}

/** PUT /admin/challenges/:id/cover — ตั้งรูปปกการ์ด (data URL) หรือส่ง "" เพื่อลบ (ต้องเป็น admin) */
export async function apiAdminSetCover(
  id: string,
  imageUrl: string
): Promise<{ message: string }> {
  return apiFetch<{ message: string }>(`/admin/challenges/${id}/cover`, {
    method: "PUT",
    auth: true,
    body: { image_url: imageUrl },
  });
}

/** DELETE /admin/challenges/:id — ลบด่าน (ต้องเป็น admin) */
export async function apiAdminDeleteChallenge(
  id: string
): Promise<{ message: string }> {
  return apiFetch<{ message: string }>(`/admin/challenges/${id}`, {
    method: "DELETE",
    auth: true,
  });
}

// --------------------------------------------------------------------------
// เพิ่มด่านแบบอัปโหลดสคริปต์ (build เข้า image) + ติดตามสถานะ build
// --------------------------------------------------------------------------
export type UploadChallengeResult = {
  message: string;
  id: string;
  port: number;
  build_id: string;
};

export type BuildStatus = {
  build_id: string;
  status: "building" | "success" | "failed";
  error: string | null;
  log_tail: string[];
};

/** POST /admin/challenges/upload — อัปโหลดไฟล์ (multipart) แล้วสั่ง build */
export async function apiAdminUploadChallenge(
  form: FormData
): Promise<UploadChallengeResult> {
  // multipart: ห้ามตั้ง Content-Type เอง ให้ browser ใส่ boundary ให้
  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let res: Response;
  try {
    res = await fetch(`${API_URL}/admin/challenges/upload`, {
      method: "POST",
      headers,
      body: form,
    });
  } catch {
    throw new Error("เชื่อมต่อเซิร์ฟเวอร์ไม่ได้ (backend เปิดอยู่ไหม?)");
  }
  const data = (await res.json().catch(() => ({}))) as {
    error?: string;
    message?: string;
  };
  if (!res.ok) throw new Error(data.error || data.message || "อัปโหลดไม่สำเร็จ");
  return data as unknown as UploadChallengeResult;
}

/** GET /admin/challenges/build/:id — ถามสถานะ build */
export async function apiAdminBuildStatus(
  buildId: string
): Promise<BuildStatus> {
  return apiFetch<BuildStatus>(`/admin/challenges/build/${buildId}`, {
    auth: true,
  });
}

/** POST /admin/challenges/:id/activate — build สำเร็จ เปิดให้เล่น */
export async function apiAdminActivateChallenge(
  id: string
): Promise<{ message: string }> {
  return apiFetch<{ message: string }>(`/admin/challenges/${id}/activate`, {
    method: "POST",
    auth: true,
  });
}

/** POST /admin/challenges/:id/rollback — build ล้ม ถอดด่านออก */
export async function apiAdminRollbackChallenge(
  id: string
): Promise<{ message: string }> {
  return apiFetch<{ message: string }>(`/admin/challenges/${id}/rollback`, {
    method: "POST",
    auth: true,
  });
}
