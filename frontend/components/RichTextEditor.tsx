"use client";

import { useEffect } from "react";
import {
  useEditor,
  EditorContent,
  BubbleMenu,
  FloatingMenu,
  type Editor,
} from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import Link from "@tiptap/extension-link";
import Image from "@tiptap/extension-image";
import Placeholder from "@tiptap/extension-placeholder";
import { fileToCardImage } from "@/lib/cardImages";
import {
  Bold,
  Italic,
  Heading2,
  Heading3,
  Quote,
  Code,
  Code2,
  List,
  ListOrdered,
  Link as LinkIcon,
  Image as ImageIcon,
  Minus,
} from "lucide-react";
import RteStyles from "./rteStyles";

/**
 * RichTextEditor — ตัวเขียนบทเรียนแบบ Medium (WYSIWYG) ด้วย TipTap
 *  - พิมพ์แล้วเห็นผลจริงทันที (ตัวหนาเป็นตัวหนา ไม่เห็นสัญลักษณ์)
 *  - เลือกข้อความ → แถบจัดรูปแบบเด้งขึ้น (ตัวหนา/เอียง/ลิงก์/หัวข้อ/quote/code)
 *  - บรรทัดว่าง → ปุ่ม + โผล่ด้านซ้าย ให้แทรกหัวข้อ/ลิสต์/โค้ด/รูป/เส้นคั่น
 *  - เก็บเป็น HTML (ส่งออกผ่าน onChange)
 */
export default function RichTextEditor({
  value,
  onChange,
}: {
  value: string;
  onChange: (html: string) => void;
}) {
  const editor = useEditor({
    immediatelyRender: false, // สำคัญสำหรับ Next (กัน hydration mismatch)
    extensions: [
      StarterKit,
      Link.configure({ openOnClick: false, autolink: true }),
      Image,
      Placeholder.configure({
        placeholder: "เขียนเนื้อหาบทเรียนที่นี่... เลือกข้อความเพื่อจัดรูปแบบ",
      }),
    ],
    content: value || "",
    editorProps: {
      attributes: { class: "rte editor min-h-[360px] focus:outline-none" },
    },
    onUpdate: ({ editor }) => onChange(editor.getHTML()),
  });

  // ถ้า value ถูกเปลี่ยนจากข้างนอก (เช่นเปิดแก้บทเรียนอื่น) ให้โหลดเนื้อหาใหม่
  // แต่ไม่แตะตอนผู้ใช้กำลังพิมพ์ (editor focused) จะได้ไม่เด้งเคอร์เซอร์
  useEffect(() => {
    if (!editor) return;
    if (!editor.isFocused && value !== editor.getHTML()) {
      editor.commands.setContent(value || "", false);
    }
  }, [value, editor]);

  return (
    <div className="rounded-xl overflow-hidden border border-[#4a4843] bg-[#31302E]">
      <RteStyles />

      {/* แถบจัดรูปแบบเวลาเลือกข้อความ (เหมือน Medium) */}
      {editor && (
        <BubbleMenu
          editor={editor}
          tippyOptions={{ duration: 120 }}
          className="flex items-center gap-0.5 bg-[#1C1A16] border border-[#4a4843] rounded-lg px-1 py-1 shadow-2xl"
        >
          <MenuBtn
            active={editor.isActive("bold")}
            onClick={() => editor.chain().focus().toggleBold().run()}
            icon={Bold}
            title="ตัวหนา"
          />
          <MenuBtn
            active={editor.isActive("italic")}
            onClick={() => editor.chain().focus().toggleItalic().run()}
            icon={Italic}
            title="ตัวเอียง"
          />
          <MenuBtn
            active={editor.isActive("link")}
            onClick={() => setLink(editor)}
            icon={LinkIcon}
            title="ลิงก์"
          />
          <span className="w-px h-5 bg-[#4a4843] mx-0.5" />
          <MenuBtn
            active={editor.isActive("heading", { level: 2 })}
            onClick={() =>
              editor.chain().focus().toggleHeading({ level: 2 }).run()
            }
            icon={Heading2}
            title="หัวข้อใหญ่"
          />
          <MenuBtn
            active={editor.isActive("heading", { level: 3 })}
            onClick={() =>
              editor.chain().focus().toggleHeading({ level: 3 }).run()
            }
            icon={Heading3}
            title="หัวข้อย่อย"
          />
          <MenuBtn
            active={editor.isActive("blockquote")}
            onClick={() => editor.chain().focus().toggleBlockquote().run()}
            icon={Quote}
            title="ข้อความอ้างอิง"
          />
          <MenuBtn
            active={editor.isActive("code")}
            onClick={() => editor.chain().focus().toggleCode().run()}
            icon={Code}
            title="โค้ดในบรรทัด"
          />
        </BubbleMenu>
      )}

      {/* ปุ่ม + บนบรรทัดว่าง: แทรกบล็อกใหม่ (เหมือน Medium) */}
      {editor && (
        <FloatingMenu
          editor={editor}
          tippyOptions={{ duration: 120, placement: "left-start" }}
          className="flex items-center gap-0.5 bg-[#1C1A16] border border-[#4a4843] rounded-lg px-1 py-1 shadow-2xl"
        >
          <MenuBtn
            onClick={() =>
              editor.chain().focus().toggleHeading({ level: 2 }).run()
            }
            icon={Heading2}
            title="หัวข้อใหญ่"
          />
          <MenuBtn
            onClick={() =>
              editor.chain().focus().toggleHeading({ level: 3 }).run()
            }
            icon={Heading3}
            title="หัวข้อย่อย"
          />
          <MenuBtn
            onClick={() => editor.chain().focus().toggleBulletList().run()}
            icon={List}
            title="ลิสต์"
          />
          <MenuBtn
            onClick={() => editor.chain().focus().toggleOrderedList().run()}
            icon={ListOrdered}
            title="ลิสต์ตัวเลข"
          />
          <MenuBtn
            onClick={() => editor.chain().focus().toggleCodeBlock().run()}
            icon={Code2}
            title="บล็อกโค้ด"
          />
          <MenuBtn
            onClick={() => editor.chain().focus().toggleBlockquote().run()}
            icon={Quote}
            title="ข้อความอ้างอิง"
          />
          <MenuBtn
            onClick={() => insertImage(editor)}
            icon={ImageIcon}
            title="แทรกรูป (วาง URL)"
          />
          <MenuBtn
            onClick={() => editor.chain().focus().setHorizontalRule().run()}
            icon={Minus}
            title="เส้นคั่น"
          />
        </FloatingMenu>
      )}

      <div className="p-6">
        <EditorContent editor={editor} />
      </div>
    </div>
  );
}

function setLink(editor: Editor) {
  const prev = editor.getAttributes("link").href as string | undefined;
  const url = window.prompt("ใส่ลิงก์ (URL) — เว้นว่างเพื่อเอาลิงก์ออก", prev || "");
  if (url === null) return; // กดยกเลิก
  if (url === "") {
    editor.chain().focus().extendMarkRange("link").unsetLink().run();
    return;
  }
  editor
    .chain()
    .focus()
    .extendMarkRange("link")
    .setLink({ href: url })
    .run();
}

function insertImage(editor: Editor) {
  // เลือกไฟล์รูปจากเครื่อง -> ย่อเป็น data URL -> แทรกลงเนื้อหาเลย
  // (ยังรองรับวาง URL ได้ด้วย ถ้ากดยกเลิกการเลือกไฟล์)
  const input = document.createElement("input");
  input.type = "file";
  input.accept = "image/png,image/jpeg,image/webp";
  input.onchange = async () => {
    const file = input.files?.[0];
    if (!file) return;
    try {
      const dataUrl = await fileToCardImage(file);
      editor.chain().focus().setImage({ src: dataUrl }).run();
    } catch (err) {
      alert(err instanceof Error ? err.message : "แทรกรูปไม่สำเร็จ");
    }
  };
  input.click();
}

function MenuBtn({
  active = false,
  onClick,
  icon: Icon,
  title,
}: {
  active?: boolean;
  onClick: () => void;
  icon: typeof Bold;
  title: string;
}) {
  return (
    <button
      type="button"
      title={title}
      onClick={onClick}
      className={`w-8 h-8 inline-flex items-center justify-center rounded-md cursor-pointer transition-colors ${
        active
          ? "bg-[#0B7A72] text-[#F2F4F1]"
          : "text-[#F2F4F1]/75 hover:bg-[#31302E] hover:text-[#FFB020]"
      }`}
    >
      <Icon className="w-[18px] h-[18px]" />
    </button>
  );
}
