import Navbar from "@/components/Navbar";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex flex-col bg-[#F2F4F1] text-[#1C1A16] overflow-x-hidden">
      <Navbar />
      <main className="flex-1 flex flex-col w-full max-w-[1180px] mx-auto px-6 lg:px-12 py-8">
        {children}
      </main>
    </div>
  );
}
