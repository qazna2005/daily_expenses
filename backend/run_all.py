import os
import sys
import asyncio
import uvicorn
from dotenv import load_dotenv

# Muhit o'zgaruvchilarini yuklash
load_dotenv()


async def run_fastapi():
    """FastAPI serverini ishga tushirish (host: 0.0.0.0, port: 8000)."""
    port = int(os.getenv("PORT", "8000"))
    config = uvicorn.Config(
        app="main:app",
        host="0.0.0.0",
        port=port,
        reload=False,
        log_level="info"
    )
    server = uvicorn.Server(config)
    await server.serve()


async def run_bot():
    """Telegram botni ishga tushirish (agar BOT_TOKEN mavjud bo'lsa)."""
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    if not bot_token:
        print("\n" + "=" * 60)
        print("ℹ️ BOT_TOKEN .env faylida belgilanmagan.")
        print("Telegram botni ishga tushirish uchun .env fayliga BOT_TOKEN=... qo'shing.")
        print("FastAPI serveri odatiy tartibda ishlamoqda: http://localhost:8000/docs")
        print("=" * 60 + "\n")
        return

    from bot_old import start_bot
    await start_bot()


async def main():
    print("=" * 60)
    print("🚀 DAILY_EXPENSES — BACKEND VA TELEGRAM BOT TIZIMI ISHGA TUSHMOQDA")
    print("=" * 60)
    await asyncio.gather(run_fastapi(), run_bot())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("\n🛑 Server to'xtatildi.")
