export const CATEGORIES = {
  "SQL Injection": {
    short: "SQLi",
    badge: "bg-[#842E2E] text-[#F2F4F1]",
    dot: "bg-[#842E2E]",
    bar: "bg-[#842E2E]",
  },
  XSS: {
    short: "XSS",
    badge: "bg-[#FFB020] text-[#1C1A16]",
    dot: "bg-[#FFB020]",
    bar: "bg-[#FFB020]",
  },
  CSRF: {
    short: "CSRF",
    badge: "bg-[#A9761A] text-[#F2F4F1]",
    dot: "bg-[#A9761A]",
    bar: "bg-[#A9761A]",
  },
  IDOR: {
    short: "IDOR",
    badge: "bg-[#0B7A72] text-[#F2F4F1]",
    dot: "bg-[#0B7A72]",
    bar: "bg-[#0B7A72]",
  },
} as const;

export type CategoryName = keyof typeof CATEGORIES;
