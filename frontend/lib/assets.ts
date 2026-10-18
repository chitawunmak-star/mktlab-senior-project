// lib/assets.ts
export const SVG_ASSETS = {
  // พื้นหลังสัญลักษณ์ $ ; { } >_ หน้า Login
  loginBg: "/SVG-MKTT1/Login.svg",

  // รูปโปรไฟล์ค่าเริ่มต้น (สามารถเปลี่ยนได้ทีหลัง)
  defaultAvatar: "/SVG-MKTT1/SVG03.svg",

  // หน้า Home: แฮกเกอร์นั่งหน้าโน้ตบุ๊ก (?!!) และ แฮกเกอร์ถือดอกไม้
  homeHeroHacker: "/SVG-MKTT1/SVG01.svg",
  homeFlowerHacker: "/SVG-MKTT1/SVG06.svg",

  // หน้า Register: แฮกเกอร์อ่านหนังสือพิมพ์ NEWS OF THE TIMES
  registerNewspaper: "/SVG-MKTT1/SVG05.svg",

  // หน้า Dashboard: แฮกเกอร์หมวกขาวโผล่ในแบนเนอร์ Hi, NEWBIE01
  dashboardBannerSpy: "/SVG-MKTT1/SVG04.svg",

  // หน้า Learning Path (พื้นหลังแฟ้ม)
  learningPathFolderBg: "/SVG-MKTT1/SVG-learn.svg",
  documentIcon: "/SVG-MKTT1/file.svg",

  // รูปปกด่านใน Dashboard
  challengeStoredXss: "/SVG-MKTT1/img01.svg",
  challengeLoginBypass: "/SVG-MKTT1/img02.svg",
} as const;
