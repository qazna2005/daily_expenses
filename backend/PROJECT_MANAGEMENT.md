# “Daily_expenses” — Loyihalarni Boshqarish Hujjatlari To‘plami

> **Fan:** Loyihalarni boshqarish
> **Loyiha nomi:** “Daily_expenses” — Kundalik daromad va xarajatlarni boshqarish hamda optimallashtirish tizimi
> **Jamoa:** 3 kishi (Mobile Developer, Backend Developer, AI Developer)
> **Texnologiyalar:** Flutter (Dart), FastAPI (Python), MySQL, JWT, PyMySQL, SQLAlchemy

---

## 1. Project Charter (Loyiha Pasporti)

| Parametr | Tavsif |
|---|---|
| **Loyiha nomi** | Daily_expenses |
| **Boshlanish sanasi** | 2026-yil 1-fevral |
| **Tugash sanasi** | 2026-yil 1-may (13 hafta) |
| **Loyiha menejeri** | Jamoa yetakchisi |
| **Loyiha maqsadi** | Foydalanuvchilarning kundalik daromad va xarajatlarini qayd etish, toifalarga ajratish, budjet nazoratini olib borish va sun'iy intellekt (AI) yordamida shaxsiy moliyaviy maslahatlar beruvchi yagona ekotizim (Mobil ilova + Backend API + AI tahlil) yaratish. |
| **Kutilayotgan natijalar** | - Ishlaydigan Flutter mobil ilovasi<br>- Ishlaydigan FastAPI backend serveri (REST API)<br>- MySQL ma'lumotlar bazasi<br>- AI tahlil va maslahat moduli<br>- Loyiha boshqaruvi hujjatlari va taqdimot |
| **Asosiy manfaatdor tomonlar (Stakeholders)** | Universitet o'qituvchilari, loyiha jamoasi, talabalar va shaxsiy moliyasini boshqarmoqchi bo'lgan foydalanuvchilar. |
| **Asosiy cheklovlar** | Muddat: 13 hafta; Budjet: talabalar loyihasi (minimal xarajatlar); Aloqa: REST API orqali. |

---

## 2. WBS (Work Breakdown Structure — Ishlar Iyerarxik Tuzilmasi)

```mermaid
graph TD
    Root["1. Daily_expenses Loyihasi"]

    P1["1. Loyihani boshlash"]
    P2["2. Tahlil va Rejalashtirish"]
    P3["3. Arxitektura va Loyihalash"]
    P4["4. Dasturlash (Development)"]
    P5["5. Integratsiya"]
    P6["6. Testlash va Sifat nazorati"]
    P7["7. Joylashtirish (Deployment)"]
    P8["8. Yakunlash va Himoya"]

    Root --> P1
    Root --> P2
    Root --> P3
    Root --> P4
    Root --> P5
    Root --> P6
    Root --> P7
    Root --> P8

    P1 --> P1_1["1.1 Muammoni aniqlash"]
    P1 --> P1_2["1.2 Maqsad va vazifalar"]
    P1 --> P1_3["1.3 Jamoa rollari taqsimoti"]

    P2 --> P2_1["2.1 Texnik topshiriq (TT)"]
    P2 --> P2_2["2.2 Foydalanuvchi talablari"]
    P2 --> P2_3["2.3 Risklar va WBS reja"]

    P3 --> P3_1["3.1 Mobil UI/UX (Figma)"]
    P3 --> P3_2["3.2 Database ER-diagramma"]
    P3 --> P3_3["3.3 REST API arxitekturasi"]

    P4 --> P4_1["4.1 Mobil ilova (Flutter)"]
    P4 --> P4_2["4.2 Backend (FastAPI + JWT)"]
    P4 --> P4_3["4.3 Database (MySQL)"]
    P4 --> P4_4["4.4 AI Modul (Analytics & Ask)"]

    P5 --> P5_1["5.1 Flutter + Backend API"]
    P5 --> P5_2["5.2 Backend + AI Modul"]

    P6 --> P6_1["6.1 API Unit testlari"]
    P6 --> P6_2["6.2 Mobil UI testlari"]
    P6 --> P6_3["6.3 Xavfsizlik va yuklama testi"]

    P7 --> P7_1["7.1 Server sozlash (VPS)"]
    P7 --> P7_2["7.2 Domain va HTTPS"]
    P7 --> P7_3["7.3 APK yig'ish"]

    P8 --> P8_1["8.1 Texnik hisobot"]
    P8 --> P8_2["8.2 Taqdimot (10-15 slayd)"]
    P8 --> P8_3["8.3 Loyiha himoyasi"]
```

---

## 3. Gantt Diagrammasi (13 Haftalik Reja)

| Hafta | Bosqich nomi | Mas'ul | Asosiy natija |
|---|---|---|---|
| **1-hafta** | Loyiha tahlili, talablar va GitHub repozitoriy | Butun jamoa | Texnik topshiriq va Git muhiti |
| **2-hafta** | UI/UX dizayn, Database ER va API spesifikatsiyasi | Mobile & Backend | Figma dizayn va Database sxemasi |
| **3-hafta** | Backend asoslari, MySQL, JWT Auth va Mobil Login | Backend & Mobile | `/api/auth/*` va Login/Register ekranlari |
| **4-hafta** | Xarajatlar moduli (CRUD) va Flutter integratsiyasi | Backend & Mobile | `/api/expenses` va Xarajatlar ro'yxati |
| **5-hafta** | Daromadlar va Budjetlar moduli (limit nazorati) | Backend & Mobile | `/api/incomes`, `/api/budgets` |
| **6-hafta** | Statistika, Dashboard va Diagrammalar | Backend & Mobile | `/api/dashboard`, `/api/statistics/*`, Pie chart |
| **7-hafta** | Oraliq nazorat va ma'lumotlar bazasini optimallashtirish | Butun jamoa | Birinchi to'liq ishchi demo |
| **8-hafta** | AI tahlil va maslahat moduli (`/api/ai/*`) | AI Developer | AI xulosalari va savol-javob |
| **9-hafta** | To'liq integratsiya (Mobil + Backend + AI) | Butun jamoa | Barcha modullarning yagona ishlashi |
| **10-hafta**| Serverga joylashtirish (Deployment) va HTTPS | Backend | Jonli ishlovchi API server |
| **11-hafta**| Funksional, API, mobil va xavfsizlik testlari | Butun jamoa | Xatoliklar tuzatilgan tizim |
| **12-hafta**| Real foydalanuvchilar bilan beta-test | Butun jamoa | Foydalanuvchi fikr-mulohazalari |
| **13-hafta**| Yakuniy APK, hujjatlar to'plami va taqdimot himoyasi | Butun jamoa | Loyihaning muvaffaqiyatli topshirilishi |

---

## 4. RACI Matritsasi

*(R — Responsible (Bajaruvchi), A — Accountable (Javobgar), C — Consulted (Maslahatchi), I — Informed (Xabardor qilinuvchi))*

| Vazifalar / Modullar | Mobile Dev (1-odam) | Backend Dev (2-odam) | AI Dev (3-odam) |
|---|:---:|:---:|:---:|
| **Project Charter va WBS** | C | A / R | C |
| **Database arxitekturasi va MySQL** | I | A / R | C |
| **REST API va JWT Autentifikatsiya** | C | A / R | I |
| **Mobil UI/UX dizayn va Flutter ilova** | A / R | C | I |
| **Xarajat va Daromadlar boshqaruvi** | R | A / R | I |
| **Budjet nazorati va ogohlantirishlar** | R | A / R | C |
| **Statistika va Dashboard tahlili** | R | A / R | C |
| **AI tahlil algoritmlari va Savol-Javob** | I | C | A / R |
| **Backend + AI integratsiyasi** | I | A / R | R |
| **Mobil ilovani API bilan ulash** | A / R | C | I |
| **Xavfsizlik va testlash** | R | A / R | R |
| **Deployment va Server sozlash** | I | A / R | I |
| **Yakuniy hisobot va Taqdimot** | R | R | R |

---

## 5. Risk Register (Risklar Reyestri)

| № | Risk tavsifi | Ehtimollik (P) | Ta'sir (I) | Daraja (R) | Oldini olish va bartaraf etish chorasi (Mitigation) |
|---|---|:---:|:---:|:---:|---|
| **R1** | **Dasturlash kechikishi** (vazifalarning muddatidan kech qolishi) | O‘rta | Yuqori | **Yuqori** | Vazifalarni Gantt diagrammasi bo'yicha kichik sprintlarga ajratish, har haftalik nazorat. |
| **R2** | **Ma'lumotlar yo‘qolishi** (baza nosozligi) | Past | Yuqori | **O‘rta** | MySQL avtomatik kunlik zaxira (dump/backup) nusxalarini olish. |
| **R3** | **Server yoki tarmoq ishlamay qolishi** | O‘rta | Yuqori | **Yuqori** | Docker konteynerlar, Uvicorn monitoring va xatolarni `try-catch` bilan qayta ishlash. |
| **R4** | **AI moduli vaqtincha ishlamay qolishi** | O‘rta | O‘rta | **O‘rta** | Fallback mexanizmi: AI ishlamasa ham foydalanuvchining asosiy xarajat va hisobot funksiyalari to‘xtovsiz ishlaydi. |
| **R5** | **Xavfsizlik zaifliklari** (parol o'g'irlanishi, SQL injection) | Past | Yuqori | **Yuqori** | Parollar bcrypt bilan xeshlanadi, SQLAlchemy ORM orqali SQL injection to'liq bartaraf etilgan, JWT token muddati cheklangan. |
| **R6** | **Jamoa a'zosi vazifani bajarmasligi** | O‘rta | Yuqori | **Yuqori** | Vazifalar oldindan RACI asosida qat'iy taqsimlangan, GitHub kod commitlari orqali nazorat qilinadi. |

---

## 6. Resurslar va Budjet Rejasi

### A. Inson resurslari:
1. **Mobile Developer** — Flutter ilovasini yaratish, UI/UX, API ulanishi.
2. **Backend Developer** — FastAPI serveri, MySQL bazasi, JWT xavfsizligi, API arxitekturasi.
3. **AI Developer** — Shaxsiy moliya tahlili, tejash bo'yicha maslahatlar va savol-javob algoritmlari.

### B. Dasturiy ta'minot va vositalar (Tejamkor / Bepul):
- **IDE:** VS Code / Android Studio / PyCharm Community (Bepul)
- **Database:** MySQL 8.0 Community Server (Ochiq kodli / Bepul)
- **Til va Freymvorklar:** Python 3.13, FastAPI, Flutter (Bepul)
- **Versiya nazorati:** GitHub (Bepul)
- **Dizayn:** Figma (Bepul ta'lim tarifi)
- **Sinov vositasi:** Swagger UI (`/docs`), Postman (Bepul)

### C. Taxminiy operatsion xarajatlar (Hosting va Production):
| Modda | Narxi (oyiga) | Umumiy (3 oy) | Izoh |
|---|---|---|---|
| **VPS Server (Linux)** | $5 | $15 | FastAPI va MySQL joylashtirish uchun |
| **Domain nomi (.uz yoki .me)** | — | $8 | API manzili uchun |
| **Google Play Console hisobi** | — | $25 | Bir martalik to'lov (APK chiqarish uchun) |
| **Jami:** | | **~$48** | Minimal xarajatlar bilan to'liq ishga tushirish |
