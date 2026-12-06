# Daily_expenses — Backend API va Telegram Bot

> **2-odamning vazifasi:** Backend dasturchisi va Telegram bot yaratuvchisi
> **Loyiha maqsadi:** Flutter mobil ilovasi (1-odam), MySQL ma'lumotlar bazasi, Sun'iy intellekt AI moduli (3-odam) va Telegram botni bir-biriga uzviy bog‘lash.

---

## 🛠 Ishlatilgan Texnologiyalar

- **Dasturlash tili:** Python 3.13
- **Veb freymvork:** FastAPI (Asinxron, yuqori tezlikdagi REST API)
- **Ma'lumotlar bazasi:** MySQL 8.0 Community Server
- **ORM:** SQLAlchemy 2.0 + PyMySQL
- **Xavfsizlik:** JWT (JSON Web Tokens), Bcrypt (parollarni xeshirlash)
- **Telegram Bot:** aiogram 3.x (FSM dialoglar, inline va tezkor matn buyruqlari)
- **Validatsiya:** Pydantic v2
- **Konteynerlashtirish:** Docker, Docker Compose

---

## 📋 Vazifalar Bajarilishi bo'yicha Hisobot

### 1. Python Backend Server (FastAPI)
- FastAPI asosida to'liq asinxron REST API server yaratildi.
- Barcha so'ralgan endpointlar (`/auth/*`, `/expenses/*`, `/reports/*`, `/ai/*`, `/categories/*`) ishlab chiqildi.
- Flutter ilovasi va botdan keladigan ma'lumotlarni qabul qilish hamda qayta ishlash ta'minlandi.
- Interaktiv API hujjatlari: `http://localhost:8000/docs` (Swagger UI) va `http://localhost:8000/redoc`.

### 2. MySQL Ma'lumotlar Bazasi (5 ta asosiy jadval)
- `users`: Foydalanuvchilar (id, ism, email, password_hash, telegram_id, created_at).
- `expenses`: Xarajatlar (id, user_id, category_id, summa, izoh, sana, created_at).
- `categories`: Xarajat va daromad toifalari (Oziq-ovqat, Transport, Sog'liq, Ta'lim va h.k.).
- `ai_analyses`: AI tahlil natijalari (id, expense_id, user_id, mahsulot nomi, narx, kategoriya, zarurlik, sog'liq/xavfsizlik ogohlantirishi, tavsiya).
- `telegram_users`: Telegram akkauntlari va mobil ilovaga ulash kodi (id, telegram_id, user_id, username, link_code, is_linked).

### 3. Xarajatlarni Boshqarish (CRUD va Hisobotlar)
- Xarajat qo'shish: `POST /expenses/`
- Xarajatlarni ko'rish va filtrlash: `GET /expenses/`
- Qisman tahrirlash: `PATCH /expenses/{id}` (va to'liq `PUT /expenses/{id}`)
- O'chirish: `DELETE /expenses/{id}`
- Umumiy xarajatni hisoblash: `GET /reports/total`
- Kunlik, haftalik va oylik hisobot: `GET /reports/daily`, `GET /reports/weekly`, `GET /reports/monthly`.

### 4. Foydalanuvchilarni Ro'yxatdan O'tkazish va Xavfsizlik
- Ro'yxatdan o'tish: `POST /auth/register`
- Tizimga kirish: `POST /auth/login`
- JWT autentifikatsiya (Bearer token, 7 kunlik yaroqlilik muddati).
- Telegram orqali login: `POST /auth/telegram-login`
- Telegram bot bilan hisobni bog'lash: `POST /auth/link-telegram` (botdan olingan 6 xonali ulanish kodi orqali).
- Shaxsiy ma'lumotlar himoyasi: Har bir foydalanuvchi faqat o'ziga tegishli xarajatlarni ko'ra oladi va boshqara oladi.

### 5. Telegram Bot (`bot.py`)
- `/start` orqali tizimga kirish, foydalanuvchini aniqlash.
- Telegram akkauntini mobil ilova bilan bog'lash:
  - 1 martalik 6 xonali kod orqali (`/link`).
  - To'g'ridan-to'g'ri login orqali (`/login email parol`).
  - Bot ichida ro'yxatdan o'tish (`/register Ism email parol`).
- Xarajat kiritishning 2 xil usuli:
  1. Tugmalar va FSM dialog orqali: "➕ Xarajat qo'shish" -> Toifa tanlash -> Summa -> Izoh.
  2. Tezkor aqlli rejim: Foydalanuvchi shunchaki `25000 tushlik` yoki `60000 benzin` deb yozsa, bot avtomatik tahlil qilib bazaga saqlaydi!
- Kiritilgan har bir xarajat uchun darhol AI tahlili va sog'liq ogohlantirishini ko'rsatish.
- Kunlik, haftalik va oylik hisobotlar: `/daily`, `/weekly`, `/monthly`.
- AI moliyaviy maslahatchi: `/ai` va `/ask <savol>`.

### 6. AI Moduli Bilan Integratsiya (3-odam moduli)
- 3-odam yaratgan AI xizmatiga HTTP POST so'rov yuborish imkoniyati (`AI_SERVICE_URL`).
- AI quyidagilarni tahlil qiladi:
  - Mahsulot nomi
  - Foydalanuvchi kiritgan narx
  - Kategoriya
  - Zarurlik darajasi (`Zarur`, `O'rtacha zarur`, `Ixtiyoriy`, `Isrof / Salomatlikka zararli`)
  - Sog'liq va xavfsizlik ogohlantirishlari (tamaki, spirtli ichimlik, energetik, fast food, dori-darmonlar bo'yicha)
  - Shaxsiy tejash tavsiyasi
- Fallback mexanizmi: Agar tashqi AI moduli o'chiq bo'lsa, o'rnatilgan aqlli qoidalar tizimi uzluksiz ishlaydi va natijani qaytaradi.
- Natijalar `ai_analyses` jadvalida saqlanadi hamda Flutter ilovasi va Telegram botga uzatiladi.

### 7. Flutter Mobil Ilovasi Bilan Integratsiya (1-odam uchun)
- 1-odam uchun to'liq Dart modellar, API servis kodi va yo'riqnoma [FLUTTER_INTEGRATION_GUIDE.md](file:///d:/backend/FLUTTER_INTEGRATION_GUIDE.md) faylida keltirilgan.

### 8. Loyihani Internetga Joylashtirish (Deployment)
- Docker va Docker Compose orqali 1 buyruq bilan ishga tushirish (`docker compose up -d`).
- Ubuntu VPS uchun `systemd` xizmati va Nginx SSL sozlamalari [DEPLOYMENT_GUIDE.md](file:///d:/backend/DEPLOYMENT_GUIDE.md) faylida keltirilgan.
- Yagona master launcher: `python run_all.py` (FastAPI va Telegram botni bir vaqtda ishga tushiradi).

---

## 🚀 Ishga Tushirish Bo‘yicha Qisqa Qo‘llanma

### 1. Bog'liqliklarni o'rnatish:
```bash
pip install -r requirements.txt
```

### 2. `.env` faylini sozlash:
```env
DATABASE_URL=mysql+pymysql://root:@localhost:3306/daily_expenses?charset=utf8mb4
BOT_TOKEN=sizning_bot_tokeningiz  # @BotFather dan olinadi
SECRET_KEY=maxfiy_kalit_soz
PORT=8000
```

### 3. Server va Telegram botni bir vaqtda ishga tushirish:
```bash
python run_all.py
```

Yoki alohida-alohida:
```bash
# FastAPI serverini ishga tushirish:
uvicorn main:app --reload --port 8000

# Telegram botni ishga tushirish:
python bot.py
```

### 4. Barcha sinov testlarini o'tkazish:
```bash
python test_system.py
```
*(7 ta unit va integratsiya testlarining barchasi 100% muvaffaqiyatli o'tadi)*
