// ข้อมูลด่านจำลอง (mock) — ใช้ไปก่อนจนกว่า backend จะมี API จริง
// TODO: แทนที่ด้วยข้อมูลจาก API เมื่อ backend พร้อม (เช่น GET /challenges)

import { CategoryName } from "./categories";

export type ChallengeStatus = "solved" | "in-progress" | "new";

export type Challenge = {
  id: string;
  title: string;
  category: CategoryName;
  difficulty: 1 | 2 | 3;
  status: ChallengeStatus;
  description: string;
  progressPercent?: number; // มีเฉพาะด่านที่ status เป็น in-progress
};

export const CHALLENGES: Challenge[] = [
  {
    id: "login-bypass",
    title: "Login Bypass คลาสสิก",
    category: "SQL Injection",
    difficulty: 1,
    status: "solved",
    description:
      "ฟอร์ม Login ที่ไม่ได้กรอง input — ลองเจาะเข้าระบบโดยไม่ต้องรู้รหัสผ่านจริง",
  },
  {
    id: "stored-xss",
    title: "เว็บบอร์ด: Stored XSS",
    category: "XSS",
    difficulty: 2,
    status: "in-progress",
    description:
      "ฝัง script ผ่านช่องแสดงความคิดเห็น เพื่อขโมย session cookie ของ admin",
    progressPercent: 40,
  },
  {
    id: "blind-sqli",
    title: "Blind SQLi: ระบบค้นหาสินค้า",
    category: "SQL Injection",
    difficulty: 3,
    status: "in-progress",
    description:
      "ไม่มี error message ให้เห็น ต้องใช้เทคนิค Boolean/Time-based เพื่อดึงข้อมูล",
    progressPercent: 62,
  },
  {
    id: "csrf-transfer",
    title: "โอนเงินไม่ทันตั้งตัว",
    category: "CSRF",
    difficulty: 2,
    status: "new",
    description:
      "สร้างหน้าเว็บปลอมให้เหยื่อกดโดยไม่รู้ตัว เพื่อสั่งโอนเงินจากบัญชีเหยื่อ",
  },
  {
    id: "idor-invoice",
    title: "ใบแจ้งหนี้ของคนอื่น",
    category: "IDOR",
    difficulty: 1,
    status: "solved",
    description:
      "แก้ไข ID ใน URL เพื่อดูใบแจ้งหนี้ของผู้ใช้คนอื่นที่ไม่ใช่ของคุณ",
  },
  {
    id: "union-extraction",
    title: "Union-Based Extraction",
    category: "SQL Injection",
    difficulty: 3,
    status: "new",
    description:
      "ใช้ UNION SELECT เพื่อดึงข้อมูลตาราง admin_secrets ทั้งหมดออกมา",
  },
];

export function getSolvedCount(): number {
  return CHALLENGES.filter((c) => c.status === "solved").length;
}

export function getCategoryProgress(category: CategoryName): number {
  const inCategory = CHALLENGES.filter((c) => c.category === category);
  if (inCategory.length === 0) return 0;
  const solved = inCategory.filter((c) => c.status === "solved").length;
  return Math.round((solved / inCategory.length) * 100);
}

export function getFullyClearedCategoryCount(
  categories: CategoryName[],
): number {
  return categories.filter((cat) => getCategoryProgress(cat) === 100).length;
}

export function getContinueChallenge(): Challenge | undefined {
  const inProgress = CHALLENGES.filter((c) => c.status === "in-progress");
  if (inProgress.length === 0) return undefined;
  return inProgress.reduce((a, b) =>
    (b.progressPercent ?? 0) > (a.progressPercent ?? 0) ? b : a,
  );
}
