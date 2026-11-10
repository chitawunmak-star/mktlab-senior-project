/**
 * CoverImage — แสดงรูปปก "เต็มรูป ไม่ถูกตัด" ในกรอบขนาดคงที่
 *  - รูปจริงใช้ object-contain (เห็นครบทั้งรูป ตัวหนังสือในรูปไม่ขาด)
 *  - ช่องว่างรอบรูปเติมด้วยรูปเดียวกันแบบเบลอ -> การ์ดทุกใบยังดูเต็มกรอบเท่ากัน
 * ใช้กับรูปที่สัดส่วนไม่เท่ากัน (แอดมินอัปโหลดมาหลายขนาด)
 */
export default function CoverImage({
  src,
  alt = "",
  className = "",
}: {
  src: string;
  alt?: string;
  className?: string;
}) {
  return (
    <div className={`relative h-full w-full overflow-hidden ${className}`}>
      <img
        src={src}
        alt=""
        aria-hidden="true"
        className="absolute inset-0 h-full w-full scale-110 object-cover blur-xl opacity-60"
      />
      <img
        src={src}
        alt={alt}
        className="relative h-full w-full object-contain"
      />
    </div>
  );
}
