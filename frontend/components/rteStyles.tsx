"use client";

/**
 * RteStyles — สไตล์ของเนื้อหาบทเรียน (ใช้ร่วมกันทั้ง editor และหน้าแสดงจริง)
 * ครอบด้วย class `.rte` → ทำให้ "ตอนเขียน" กับ "ตอนขึ้นจริง" หน้าตาตรงกันเป๊ะ (WYSIWYG)
 *
 * เรนเดอร์ <style> ตรงๆ เพื่อให้ import ได้ทุก client component (ไม่ติดข้อจำกัด global CSS ของ Next)
 */
export const RTE_CSS = `
.rte { color: rgba(242,244,241,.9); font-weight: 700; line-height: 1.9; font-size: 1rem; }
.rte:focus { outline: none; }
.rte > :first-child { margin-top: 0; }
.rte h1, .rte h2 { color:#FFB020; font-weight:800; font-size:1.5rem; margin:1.6rem 0 .7rem; line-height:1.3; }
.rte h3 { color:#FFB020; font-weight:800; font-size:1.2rem; margin:1.3rem 0 .5rem; }
.rte p { margin:.7rem 0; }
.rte a { color:#0B7A72; text-decoration:underline; word-break:break-word; }
.rte strong { color:#FFB020; }
.rte em { font-style: italic; }
.rte ul { list-style: disc; padding-left:1.6rem; margin:.7rem 0; }
.rte ol { list-style: decimal; padding-left:1.6rem; margin:.7rem 0; }
.rte li { margin:.35rem 0; }
.rte li > p { margin:.2rem 0; }
.rte blockquote { border-left:4px solid #0B7A72; padding-left:1rem; font-style:italic; color:rgba(242,244,241,.7); margin:1rem 0; }
.rte pre { background:#1C1A16; color:#0B7A72; border-radius:1rem; padding:1rem 1.1rem; overflow-x:auto; margin:1rem 0; font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:.9rem; white-space:pre-wrap; word-break:break-word; }
.rte pre code { background:transparent; color:inherit; padding:0; }
.rte :not(pre) > code { background:#1C1A16; color:#0B7A72; padding:.12rem .4rem; border-radius:.35rem; font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:.9em; }
.rte img { max-width:100%; height:auto; border-radius:.9rem; margin:1rem 0; }
.rte hr { border:0; border-top:1px solid rgba(190,190,190,.25); margin:1.6rem 0; }
/* placeholder ของ editor (จาก extension Placeholder) */
.rte p.is-editor-empty:first-child::before {
  content: attr(data-placeholder);
  color: rgba(242,244,241,.3);
  float: left; height: 0; pointer-events: none;
}
.ProseMirror-focused { outline: none; }
`;

export default function RteStyles() {
  return <style>{RTE_CSS}</style>;
}
