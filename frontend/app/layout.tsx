import type { Metadata } from "next";
import { Space_Mono, Noto_Sans_Thai } from "next/font/google";
import "./globals.css";

// 1. ฟอนต์หลัก: Space Mono (ใช้กับภาษาอังกฤษ ตัวเลข สัญลักษณ์ทั้งหมด)
const spaceMono = Space_Mono({
  weight: ["400", "700"],
  subsets: ["latin"],
  variable: "--font-space-mono",
});

// 2. ฟอนต์สำรองสำหรับภาษาไทยตัวเดียวกับที่ Figma ใช้แสดงผล
const notoSansThai = Noto_Sans_Thai({
  weight: ["400", "700"],
  subsets: ["thai"],
  variable: "--font-noto-thai",
});

export const metadata: Metadata = {
  title: "MKTLAB — Penetration Testing Training Platform",
  description: "สนามเด็กเล่นของ Cybersecurity",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="th"
      data-theme="mktlab"
      className={`${spaceMono.variable} ${notoSansThai.variable}`}
    >
      <body className="min-h-screen flex flex-col font-mono antialiased bg-bg text-ink">
        {children}
      </body>
    </html>
  );
}
