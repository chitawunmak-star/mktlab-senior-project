// lib/cardImages.ts
import { SVG_ASSETS } from "./assets";
import { challengeCoverUrl } from "./api";

const STORAGE_KEY = "mktlab_challenge_card_images";
const MAX_FILE_MB = 8; // กันไฟล์ต้นฉบับใหญ่เกินก่อนเริ่มย่อ
const MAX_WIDTH = 640; // ย่อให้กว้างไม่เกินนี้ (การ์ดแสดงแค่ ~350px)

// รูปเริ่มต้นผูกตาม id ด่าน
const DEFAULT_BY_ID: Record<string, string> = {
  "sqli-login": SVG_ASSETS.challengeLoginBypass,
  "stored-xss": SVG_ASSETS.challengeStoredXss,
  "suid-privesc": SVG_ASSETS.challengeStoredXss,
  "idor-files": SVG_ASSETS.challengeLoginBypass,
};

// รูปเริ่มต้นผูกตามหมวดหมู่ (กรณี Admin สร้างด่านใหม่)
const DEFAULT_BY_CATEGORY: Record<string, string> = {
  "SQL Injection": SVG_ASSETS.challengeLoginBypass,
  XSS: SVG_ASSETS.challengeStoredXss,
  CSRF: SVG_ASSETS.challengeLoginBypass,
  IDOR: SVG_ASSETS.challengeLoginBypass,
  "OS / Linux": SVG_ASSETS.challengeStoredXss,
};

// ---- ของเดิม (legacy): รูปที่เคยเก็บใน localStorage ของเบราว์เซอร์ ----
// ตอนนี้รูปปกเก็บใน DB แล้ว ฟังก์ชันชุดนี้เหลือไว้ให้หน้า admin
// "ย้ายรูปเก่าขึ้นเซิร์ฟเวอร์" ได้เท่านั้น (ไม่ใช้แสดงผลการ์ดอีกแล้ว)
// ดึงรูปที่ Admin อัปโหลดไว้ทั้งหมด { challengeId: dataUrl }
export function getCustomCardImages(): Record<string, string> {
  if (typeof window === "undefined") return {};
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

// รูปที่อัปโหลดเองของด่านนี้ (ว่าง = ยังไม่เคยอัปโหลด ไม่รวมรูปเริ่มต้น)
export function getCustomCardImage(challengeId: string): string {
  return getCustomCardImages()[challengeId] ?? "";
}

// บันทึก/เปลี่ยน/ลบ รูปของด่าน (imageUrl ว่าง = ลบ) คืน true ถ้าบันทึกสำเร็จ
export function setCustomCardImage(
  challengeId: string,
  imageUrl: string,
): boolean {
  if (typeof window === "undefined" || !challengeId) return false;
  const current = getCustomCardImages();
  if (imageUrl.trim()) {
    current[challengeId] = imageUrl.trim();
  } else {
    delete current[challengeId];
  }
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(current));
    return true;
  } catch {
    // พื้นที่ localStorage เต็ม (ประมาณ 5 MB) หรือเบราว์เซอร์ปิดการเก็บข้อมูล
    return false;
  }
}

// อ่านไฟล์รูปจากเครื่อง -> ย่อ -> คืนเป็น data URL (JPEG) ขนาดเล็กพอเก็บได้
export function fileToCardImage(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    if (!file.type.startsWith("image/")) {
      reject(new Error("ไฟล์ที่เลือกไม่ใช่รูปภาพ"));
      return;
    }
    if (file.size > MAX_FILE_MB * 1024 * 1024) {
      reject(new Error(`ไฟล์ใหญ่เกิน ${MAX_FILE_MB} MB`));
      return;
    }

    const objectUrl = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      URL.revokeObjectURL(objectUrl);
      if (!img.width || !img.height) {
        reject(new Error("อ่านขนาดรูปไม่ได้"));
        return;
      }
      const scale = Math.min(1, MAX_WIDTH / img.width);
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(img.width * scale);
      canvas.height = Math.round(img.height * scale);
      const ctx = canvas.getContext("2d");
      if (!ctx) {
        reject(new Error("ย่อรูปไม่สำเร็จ"));
        return;
      }
      ctx.fillStyle = "#1C1A16"; // PNG โปร่งใสจะได้พื้นหลังเดียวกับกรอบรูปการ์ด
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      resolve(canvas.toDataURL("image/jpeg", 0.82));
    };
    img.onerror = () => {
      URL.revokeObjectURL(objectUrl);
      reject(new Error("อ่านไฟล์รูปไม่สำเร็จ"));
    };
    img.src = objectUrl;
  });
}

// ฟังก์ชันหลักสำหรับดึงรูปของการ์ดแต่ละด่าน
export function resolveChallengeImage(challenge: {
  id: string;
  category: string;
  image?: string;
  image_url?: string;
  cover_version?: string;
}): string {
  // 1. ถ้า Backend ส่ง image / image_url มา ใช้ค่าจาก Backend ก่อน
  if (challenge.image_url) return challenge.image_url;
  if (challenge.image) return challenge.image;

  // 2. รูปที่ Admin อัปโหลดไว้ (เก็บใน DB บนเซิร์ฟเวอร์ -> ทุกคนเห็นเหมือนกัน)
  if (challenge.cover_version) {
    return challengeCoverUrl(challenge.id, challenge.cover_version);
  }

  // 3. รูปเริ่มต้นตาม id หรือหมวด
  return (
    DEFAULT_BY_ID[challenge.id] ??
    DEFAULT_BY_CATEGORY[challenge.category] ??
    SVG_ASSETS.challengeLoginBypass
  );
}
