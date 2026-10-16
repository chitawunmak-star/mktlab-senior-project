import type { Metadata } from "next";
import { Space_Mono } from "next/font/google";
import "./globals.css";

const spaceMono = Space_Mono({
  weight: ["400", "700"],
  subsets: ["latin"],
  variable: "--font-space-mono",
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
    <html lang="th" data-theme="mktlab" className={spaceMono.variable}>
      <body className="min-h-screen flex flex-col font-mono antialiased bg-bg text-ink">
        {children}
      </body>
    </html>
  );
}
