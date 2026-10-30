// ==========================================================================
// lib/lessonCover.ts — รูปปกของบทเรียนใน Learning Path
//
// ตาราง lessons ยังไม่มีคอลัมน์เก็บรูปปก และเราไม่แตะ backend
// เลยเก็บรูปปกไว้ "ต้นเนื้อหา body" เป็นแท็ก <img data-cover> หนึ่งอัน
//   - บันทึก/ดึงไปกับ body เดิม -> ทุกคนที่เปิดเว็บเห็นรูปเดียวกัน (ไม่ใช่แค่เครื่อง admin)
//   - หน้าอ่านและตัวแก้ไขจะ "แยกรูปปกออก" ก่อน เลยไม่ไปซ้อนในเนื้อบทความ
// ==========================================================================

// รูปแบบเข้มงวด: รับเฉพาะ JPEG แบบ base64 ที่ระบบย่อให้เอง (fileToCardImage)
// จึงไม่มีทางเอาข้อความอื่นยัดเข้ามาทางแท็กนี้ได้
const COVER_RE =
  /^\s*<img data-cover="1" src="(data:image\/jpeg;base64,[A-Za-z0-9+/=]+)" alt="">/;

/** แยกรูปปกออกจาก body -> { cover: รูปปก (ว่างถ้าไม่มี), rest: เนื้อหาที่เหลือ } */
export function splitCover(body: string): { cover: string; rest: string } {
  const m = COVER_RE.exec(body ?? "");
  if (!m) return { cover: "", rest: body ?? "" };
  return { cover: m[1], rest: body.slice(m[0].length) };
}

/** ใส่รูปปกกลับเข้าต้น body ก่อนบันทึก (cover ว่าง = ไม่มีรูปปก) */
export function joinCover(cover: string, rest: string): string {
  return cover ? `<img data-cover="1" src="${cover}" alt="">${rest}` : rest;
}

/**
 * รูปปกที่จะโชว์ของบทเรียนนี้
 * ถ้าวันหน้าเพื่อนเพิ่มช่อง cover_url ให้ backend ก็จะถูกใช้ก่อนอัตโนมัติ
 */
export function getLessonCover(lesson: {
  body: string;
  cover_url?: string;
}): string {
  return lesson.cover_url || splitCover(lesson.body).cover;
}
