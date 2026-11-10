import Link from "next/link";

export default function Logo({
  className = "",
  darkText = false,
  clickable = true,
}: {
  className?: string;
  darkText?: boolean;
  clickable?: boolean;
}) {
  const baseClass = `inline-flex items-center font-mono font-bold tracking-tight select-none ${
    darkText ? "text-[#31302E]" : "text-[#F2F4F1]"
  } ${className}`;

  const content = (
    <>
      <span className="text-[#0B7A72]">&gt;</span>
      MKTLAB_
      <span className="inline-block w-[0.45em] h-[0.95em] bg-[#0B7A72] ml-0.5 animate-blink" />
    </>
  );

  if (!clickable) {
    return <div className={baseClass}>{content}</div>;
  }

  return (
    <Link href="/dashboard" className={baseClass}>
      {content}
    </Link>
  );
}
