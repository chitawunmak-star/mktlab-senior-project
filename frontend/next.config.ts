import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  reactCompiler: true,

  // เปิดเว็บ/กดโลโก้ -> ไป Dashboard (ถ้ายังไม่ล็อกอิน Dashboard จะส่งต่อไปหน้า Login เอง) ลบ redirect นี้เพื่อเอาหน้าแรกเดิมกลับมา
  async redirects() {
    return [{ source: "/", destination: "/dashboard", permanent: false }];
  },
};

export default nextConfig;
