import Link from "next/link";

export default function Logo({
  className = "",
  darkText = false,
}: {
  className?: string;
  darkText?: boolean;
}) {
  return (
    <Link
      href="/"
      className={`inline-flex items-center font-mono font-bold tracking-tight select-none ${
        darkText ? "text-[#31302E]" : "text-[#F2F4F1]"
      } ${className}`}
    >
      <span className="text-[#0B7A72]">&gt;</span>
      MKTLAB_
      <span className="inline-block w-[0.45em] h-[0.95em] bg-[#0B7A72] ml-0.5 animate-blink" />
    </Link>
  );
}
