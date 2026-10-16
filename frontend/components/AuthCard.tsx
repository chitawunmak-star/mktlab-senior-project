export default function AuthCard({
  tagline,
  children,
  className = "",
}: {
  tagline: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`w-full max-w-[430px] bg-[#31302E] text-[#F2F4F1] rounded-2xl p-8 md:p-10 shadow-xl ${className}`}
    >
      <div className="text-center text-[11px] md:text-xs font-bold tracking-wider text-[#F2F4F1] mb-6 uppercase">
        {tagline}
      </div>
      {children}
    </div>
  );
}
