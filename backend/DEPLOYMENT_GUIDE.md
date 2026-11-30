# Daily_expenses — Loyihani Internetga Joylashtirish Qo‘llanmasi (Deployment Guide)

> **Mas'ul:** 2-odam (Backend va Telegram bot dasturchisi)
> **Server:** FastAPI (Python 3.13) + Uvicorn
> **Ma'lumotlar bazasi:** MySQL 8.0
> **Bot:** Telegram Bot (aiogram 3.x)

---

## 1. Umumiy Arxitektura va Joylashtirish Usullari

Loyihani internetga joylashtirish uchun 2 ta qulay usul tavsiya etiladi:
1. **Docker Compose orqali (Tavsiya etiladi):** FastAPI, MySQL va Telegram botni yagona buyruq bilan konteynerlarda ko‘tarish.
2. **Ubuntu Linux VPS (Native systemd):** VPS serverda to‘g‘ridan-to‘g‘ri MySQL va Python virtual muhitida `systemd` xizmati sifatida ishga tushirish.

---

## 2. 1-Usul: Docker Compose Orqali Joylashtirish (Eng oson va xavfsiz)

### Talablar:
- Linux server (Ubuntu 22.04 / 24.04 LTS)
- Serverda Docker va Docker Compose o‘rnatilgan bo‘lishi kerak:
  ```bash
  sudo apt update && sudo apt install -y docker.io docker-compose
  sudo systemctl enable --now docker
  ```

### Qadamlar:
1. Repozitoriyni serverga yuklash:
   ```bash
   git clone https://github.com/sizning_repo/daily_expenses_backend.git /var/www/daily_expenses
   cd /var/www/daily_expenses
   ```

2. `.env` faylini yaratish:
   ```bash
   cp .env.example .env
   nano .env
   ```
   Quyidagi parametrlarni to‘ldiring:
   ```env
   BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
   SECRET_KEY=juda_maxfiy_va_uzun_kalit_soz_bu_yerda_boladi
   ```

3. Loyihani ishga tushirish:
   ```bash
   docker-compose up -d --build
   ```

4. Ishlashini tekshirish:
   ```bash
   # Konteynerlar holati
   docker-compose ps

   # Loglarni jonli kuzatish
   docker-compose logs -f
   ```

FastAPI serveri `http://SERVER_IP:8000/docs` da, Telegram bot esa fonda uzluksiz ishlay boshlaydi!

---

## 3. 2-Usul: Ubuntu VPS Serverda Systemd Xizmati Bilan Sozlash

Agar Docker ishlatilmasa, serverda fon jarayonlarini doimiy (24/7) ushlab turish uchun `systemd` xizmati yaratiladi.

### A. Python va MySQL ni o‘rnatish:
```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv mysql-server git
```

### B. MySQL bazasini yaratish:
```bash
sudo mysql -u root -e "CREATE DATABASE IF NOT EXISTS daily_expenses CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
sudo mysql -u root -e "CREATE USER IF NOT EXISTS 'expenses_user'@'localhost' IDENTIFIED BY 'KuchliParol2026!';"
sudo mysql -u root -e "GRANT ALL PRIVILEGES ON daily_expenses.* TO 'expenses_user'@'localhost';"
sudo mysql -u root -e "FLUSH PRIVILEGES;"
```

### C. Loyihani sozlash:
```bash
cd /var/www/daily_expenses
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### D. Systemd Servis Faylini Yaratish (`/etc/systemd/system/daily_expenses.service`):
```ini
[Unit]
Description=Daily Expenses FastAPI Server va Telegram Bot
After=network.target mysql.service

[Service]
Type=simple
User=root
WorkingDirectory=/var/www/daily_expenses
ExecStart=/var/www/daily_expenses/venv/bin/python /var/www/daily_expenses/run_all.py
Restart=always
RestartSec=5
EnvironmentFile=/var/www/daily_expenses/.env

[Install]
WantedBy=multi-user.target
```

### E. Xizmatni faollashtirish va ishga tushirish:
```bash
sudo systemctl daemon-reload
sudo systemctl enable daily_expenses
sudo systemctl start daily_expenses
sudo systemctl status daily_expenses
```

---

## 4. Nginx Reverse Proxy va HTTPS (SSL) Sozlash

Mobil ilova (Flutter) va tashqi dunyo bilan xavfsiz HTTPS orqali bog‘lanish uchun:

1. Nginx o‘rnatish:
   ```bash
   sudo apt install -y nginx certbot python3-certbot-nginx
   ```

2. Sayt konfiguratsiyasi (`/etc/nginx/sites-available/daily_expenses`):
   ```nginx
   server {
       server_name api.dailyexpenses.uz; # Sizning domeningiz

       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }
   }
   ```

3. Konfiguratsiyani yoqish:
   ```bash
   sudo ln -s /etc/nginx/sites-available/daily_expenses /etc/nginx/sites-enabled/
   sudo nginx -t
   sudo systemctl restart nginx
   ```

4. Bepul Let's Encrypt SSL sertifikatini o‘rnatish:
   ```bash
   sudo certbot --nginx -d api.dailyexpenses.uz
   ```

---

## 5. Telegram Botni Doimiy Ishlaydigan Qilish (Keep-Alive)

1. `run_all.py` fayli orqali FastAPI va Telegram bot bitta `asyncio.gather` siklida birga ishlaydi.
2. Agar bot tasodifan tarmoq uzilishi yoki xatolik sabab to‘xtasa, `Docker` dagi `restart: always` yoki `systemd` dagi `Restart=always` parametri botni 5 soniya ichida avtomatik qayta ishga tushiradi.
3. Server qayta yonganda (reboot) avtomatik ravishda tizim bilan birga start oladi.
