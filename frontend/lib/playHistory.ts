// ประวัติการเล่นจำลอง (mock) — เก็บเฉพาะ "ผ่านด่าน" เท่านั้น
// TODO: แทนที่ด้วยข้อมูลจาก API เมื่อ backend พร้อม (เช่น GET /me/history)

import { CategoryName } from "./categories";

export type PlayHistoryEntry = {
  challengeId: string;
  title: string;
  category: CategoryName;
  when: string;
};

export const PLAY_HISTORY: PlayHistoryEntry[] = [
  {
    challengeId: "stored-xss-old",
    title: "Reflected XSS: Comment Box",
    category: "XSS",
    when: "2 ชม.ที่แล้ว",
  },
  {
    challengeId: "idor-invoice",
    title: "IDOR: Invoice Viewer",
    category: "IDOR",
    when: "2 วันก่อน",
  },
  {
    challengeId: "login-bypass",
    title: "Login Bypass คลาสสิก",
    category: "SQL Injection",
    when: "5 วันก่อน",
  },
];
