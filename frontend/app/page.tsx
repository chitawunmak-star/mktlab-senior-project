import SideBarmain from "@/components/SideBarmain";
import { SVG_ASSETS } from "@/lib/assets";

export default function HomePage() {
  return (
    <div className="min-h-screen flex flex-col bg-[#F2F4F1] text-[#1C1A16]">
      <SideBarmain />

      {/* ================= HERO SECTION (DARK SLATE) ================= */}
      <section className="relative bg-[#485056] text-[#F2F4F1] px-6 lg:px-16 py-14 lg:py-20 overflow-hidden">
        <div className="max-w-[1140px] mx-auto grid grid-cols-1 lg:grid-cols-[1fr_1.25fr] gap-10 items-center">
          {/* รูป SVG แฮกเกอร์นั่งพิมพ์คอม */}
          <div className="flex justify-center">
            <img
              src={SVG_ASSETS.homeHeroHacker}
              alt="Hacker Illustration"
              className="w-full max-w-[340px] h-auto object-contain drop-shadow-xl"
            />
          </div>

          {/* กล่องหน้าต่าง Terminal */}
          <div className="bg-[#1C1A16] rounded-xl p-6 md:p-8 min-h-[270px] flex flex-col justify-between shadow-2xl border border-[#31302E]">
            <div>
              {/* จุด 3 สีมุมซ้ายบน */}
              <div className="flex items-center gap-2.5 mb-6">
                <span className="w-3.5 h-3.5 rounded-full bg-[#842E2E] inline-block" />
                <span className="w-3.5 h-3.5 rounded-full bg-[#A9761A] inline-block" />
                <span className="w-3.5 h-3.5 rounded-full bg-[#0B7A72] inline-block" />
              </div>

              <h1 className="text-base md:text-lg font-bold tracking-wide text-[#F2F4F1] mb-3">
                PENETRATION TESTING TRAINING PLATFORM
              </h1>
              <p className="text-sm md:text-base text-[#F2F4F1]/90">
                สนามเด็กเล่นของ Cybersecurity
              </p>
            </div>

            <div className="text-sm font-bold pt-8">
              <span className="text-[#0B7A72]">root@kali</span>
              <span className="text-[#842E2E]">~workspace</span>
            </div>
          </div>
        </div>
      </section>

      {/* ================= INTRO SECTION (LIGHT) ================= */}
      <section className="flex-1 bg-[#F2F4F1] px-6 lg:px-16 py-16 flex items-center">
        <div className="max-w-[1140px] mx-auto w-full grid grid-cols-1 lg:grid-cols-[1.3fr_1fr] gap-10 items-center">
          <div className="text-center">
            <p className="text-[#31302E] text-xl md:text-2xl font-bold leading-relaxed">
              สวัสดีพวกเราคือเว็บไซต์ฝึกเจาะระบบเว็บไซต์
              <br />
              ของเรานั้นมีไว้ให้นักศึกษาที่สนใจในด้าน
              <br />
              Cybersecurityได้ลองทดสอบเจาะระบบดู
              <br />
              พร้อมกับความรู้พื้นฐานและช่องโหว่ต่างๆ
            </p>
          </div>

          <div className="flex justify-center">
            <img
              src={SVG_ASSETS.homeFlowerHacker}
              alt="Cybersecurity Intro Illustration"
              className="w-full max-w-[240px] h-auto object-contain"
            />
          </div>
        </div>
      </section>
    </div>
  );
}
