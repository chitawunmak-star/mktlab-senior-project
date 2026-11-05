"use client";

import { useMemo } from "react";
import RteStyles from "./rteStyles";

// แท็ก/แอตทริบิวต์ที่อนุญาตให้แสดง (ตรงกับที่ editor ผลิต)
const ALLOWED_TAGS = new Set([
  "P", "BR", "HR", "H1", "H2", "H3", "H4",
  "STRONG", "B", "EM", "I", "U", "S", "A",
  "UL", "OL", "LI", "BLOCKQUOTE", "PRE", "CODE", "IMG",
]);
const ALLOWED_ATTR: Record<string, Set<string>> = {
  A: new Set(["href"]),
  IMG: new Set(["src", "alt"]),
};

/**
 * sanitize — ทำความสะอาด HTML ด้วยตัว parser ของเบราว์เซอร์ (ไม่ต้องใช้ library)
 *  - ตัดแท็กที่ไม่อนุญาต (เช่น <script>) ทิ้ง
 *  - ตัด attribute อันตราย (onclick, style ฯลฯ) ทิ้ง เหลือเฉพาะที่อนุญาต
 *  - บล็อกลิงก์ javascript: และบังคับลิงก์เปิดแท็บใหม่อย่างปลอดภัย
 * ทำให้ถึงมี HTML อันตรายหลุดเข้า DB มาก็ไม่รันบนหน้าเว็บ
 */
function sanitize(html: string): string {
  if (typeof window === "undefined") return ""; // SSR: เว้นไว้ก่อน (เรนเดอร์ฝั่ง client)
  const doc = new DOMParser().parseFromString(html, "text/html");

  const walk = (parent: Element | HTMLElement) => {
    Array.from(parent.children).forEach((el) => {
      const tag = el.tagName;
      if (!ALLOWED_TAGS.has(tag)) {
        el.remove(); // แท็กไม่อนุญาต (script/style/iframe/div…) → ตัดทิ้งทั้งก้อน
        return;
      }
      const allow = ALLOWED_ATTR[tag] || new Set<string>();
      Array.from(el.attributes).forEach((attr) => {
        const name = attr.name.toLowerCase();
        // อนุญาต data:image/... เฉพาะ src ของ <img> (รูปอัปจากเครื่อง) — ยังบล็อก javascript: และ data: อื่นๆ
        const isInlineImage =
          tag === "IMG" &&
          name === "src" &&
          /^\s*data:image\/(png|jpeg|jpg|gif|webp);base64,/i.test(attr.value);
        const isBadUrl =
          (name === "href" || name === "src") &&
          /^\s*(javascript|data):/i.test(attr.value) &&
          !isInlineImage;
        if (!allow.has(name) || isBadUrl) el.removeAttribute(attr.name);
      });
      if (tag === "A") {
        el.setAttribute("target", "_blank");
        el.setAttribute("rel", "noopener noreferrer");
      }
      walk(el); // ลงลึกต่อ
    });
  };
  walk(doc.body);
  return doc.body.innerHTML;
}

/**
 * LessonContent — แสดงเนื้อหาบทเรียน (HTML จาก editor) บนหน้า Learning Path
 * สไตล์ชุดเดียวกับตอนเขียน (.rte) → ตอนขึ้นจริงหน้าตาเหมือนตอนเขียน
 */
export default function LessonContent({ html }: { html: string }) {
  const clean = useMemo(() => sanitize(html), [html]);
  return (
    <>
      <RteStyles />
      <div className="rte" dangerouslySetInnerHTML={{ __html: clean }} />
    </>
  );
}
