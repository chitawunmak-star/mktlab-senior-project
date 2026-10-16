# MKTLAB — Senior Project

Dynamic Cyber Range — เว็บฝึกเจาะระบบ (Penetration Testing Training Platform)

## โครงสร้างโปรเจค

```
mktlab-senior-project/
├── frontend/          งานฝั่งหน้าเว็บ (Next.js) — ทีม frontend
├── backend/           งานฝั่งหลังบ้าน — ทีม backend
│   ├── platform-backend/   auth (login/register) + API
│   ├── lab-manager/        สร้าง/ลบ lab + ตรวจ flag
│   ├── challenges/         โจทย์ช่องโหว่ (Docker images)
│   └── database/           MySQL schema + docker-compose
├── docs/              เอกสารกลาง — อ่านก่อนเริ่มทำงาน
│   ├── API-CONTRACT.md     ⭐ สัญญา API ที่ 2 ฝั่งยึดร่วมกัน
│   └── TEAM-GIT-GUIDE.md   คู่มือ git สำหรับทีม
└── README.md
```

## เริ่มต้นยังไง

1. อ่าน `docs/TEAM-GIT-GUIDE.md` — วิธีใช้ git ร่วมกัน
2. อ่าน `docs/API-CONTRACT.md` — สิ่งที่ 2 ฝั่งต้องทำให้ตรงกัน
3. รันแต่ละส่วนตาม README ในโฟลเดอร์นั้นๆ

## ทีม

- Frontend: (เพื่อน)
- Backend: chitawunmak
