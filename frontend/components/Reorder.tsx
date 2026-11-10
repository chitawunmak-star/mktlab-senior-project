"use client";

import { useState } from "react";
import { ChevronDown, ChevronUp, GripVertical } from "lucide-react";

/**
 * useReorder — ให้รายการในหน้า Admin "ลากเพื่อเรียง" หรือ "กดลูกศรขึ้น/ลง" ได้
 *  - เปลี่ยนบนจอทันที แล้วบันทึกลำดับใหม่ทั้งชุดไปที่ backend (save)
 *  - บันทึกไม่สำเร็จ -> ย้อนกลับลำดับเดิม
 */
export function useReorder<T extends { sort_order?: number }>({
  items,
  setItems,
  save,
  onSaved,
  onError,
}: {
  items: T[];
  setItems: (items: T[]) => void;
  save: (items: T[]) => Promise<unknown>;
  onSaved?: () => void;
  onError?: (message: string) => void;
}) {
  const [dragIndex, setDragIndex] = useState<number | null>(null);
  const [overIndex, setOverIndex] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);

  async function move(from: number, to: number) {
    if (from === to || to < 0 || to >= items.length || saving) return;
    const before = items;
    const next = [...items];
    const [moved] = next.splice(from, 1);
    next.splice(to, 0, moved);
    const renumbered = next.map((it, i) => ({ ...it, sort_order: i + 1 }));
    setItems(renumbered);
    setSaving(true);
    try {
      await save(renumbered);
      onSaved?.();
    } catch (e) {
      setItems(before);
      onError?.(e instanceof Error ? e.message : "บันทึกลำดับไม่สำเร็จ");
    } finally {
      setSaving(false);
    }
  }

  /** props ใส่ให้แต่ละแถว (ลากวางได้) */
  function rowProps(index: number) {
    return {
      draggable: !saving,
      onDragStart: (e: React.DragEvent) => {
        setDragIndex(index);
        e.dataTransfer.effectAllowed = "move";
      },
      onDragOver: (e: React.DragEvent) => {
        if (dragIndex === null) return;
        e.preventDefault();
        if (overIndex !== index) setOverIndex(index);
      },
      onDrop: (e: React.DragEvent) => {
        e.preventDefault();
        if (dragIndex !== null) move(dragIndex, index);
        setDragIndex(null);
        setOverIndex(null);
      },
      onDragEnd: () => {
        setDragIndex(null);
        setOverIndex(null);
      },
      "data-dragging": dragIndex === index || undefined,
      "data-drop-target": (overIndex === index && dragIndex !== index) || undefined,
    };
  }

  return { move, rowProps, saving };
}

/** คลาสเสริมของแถวตอนกำลังลาก / เป็นจุดวาง */
export const reorderRowClass =
  "transition-[opacity,box-shadow] data-[dragging]:opacity-40 data-[drop-target]:ring-2 data-[drop-target]:ring-[#FFB020]";

/** ปุ่มจับลาก + ลูกศรขึ้น/ลง ด้านซ้ายของแถว */
export function ReorderControls({
  index,
  total,
  disabled,
  onMove,
}: {
  index: number;
  total: number;
  disabled?: boolean;
  onMove: (from: number, to: number) => void;
}) {
  const btn =
    "w-7 h-6 inline-flex items-center justify-center rounded-md text-[#F2F4F1]/70 hover:text-[#FFB020] hover:bg-[#1C1A16] disabled:opacity-25 disabled:hover:bg-transparent disabled:hover:text-[#F2F4F1]/70 cursor-pointer disabled:cursor-not-allowed";
  return (
    <div className="flex items-center gap-1 shrink-0">
      <GripVertical
        className="w-4 h-4 text-[#F2F4F1]/40 cursor-grab active:cursor-grabbing"
        aria-hidden="true"
      />
      <div className="flex flex-col">
        <button
          type="button"
          className={btn}
          disabled={disabled || index === 0}
          onClick={() => onMove(index, index - 1)}
          aria-label="เลื่อนขึ้น"
          title="เลื่อนขึ้น"
        >
          <ChevronUp className="w-4 h-4" />
        </button>
        <button
          type="button"
          className={btn}
          disabled={disabled || index === total - 1}
          onClick={() => onMove(index, index + 1)}
          aria-label="เลื่อนลง"
          title="เลื่อนลง"
        >
          <ChevronDown className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}
