import os
import re
import asyncio
import logging
from datetime import date
from html import escape as html_escape

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from dotenv import load_dotenv

import models
import schemas
import crud
import ai_service
from database import SessionLocal

# Muhit o'zgaruvchilarini yuklash
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

# Loglarni sozlash
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# FSM holatlari
class ExpenseState(StatesGroup):
    waiting_for_category = State()
    waiting_for_amount = State()
    waiting_for_description = State()


class QuickRegisterState(StatesGroup):
    waiting_for_name = State()
    waiting_for_email = State()
    waiting_for_password = State()


# =====================================================================
# KLAVIATURALAR (KEYBOARDS)
# =====================================================================

def get_main_keyboard(is_linked: bool = True) -> ReplyKeyboardMarkup:
    if is_linked:
        kb = [
            [KeyboardButton(text="➕ Xarajat qo'shish"), KeyboardButton(text="📋 Xarajatlar ro'yxati")],
            [KeyboardButton(text="📅 Kunlik hisobot"), KeyboardButton(text="📊 Haftalik hisobot")],
            [KeyboardButton(text="🗓 Oylik hisobot"), KeyboardButton(text="🤖 AI Tahlil")],
            [KeyboardButton(text="👤 Hisobim / Profil"), KeyboardButton(text="❓ Yordam")]
        ]
    else:
        kb = [
            [KeyboardButton(text="🔗 Mobil ilovaga ulash"), KeyboardButton(text="⚡️ Yangi akkaunt ochish")],
            [KeyboardButton(text="❓ Yordam")]
        ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


def get_categories_keyboard() -> InlineKeyboardMarkup:
    # Standart xarajat toifalari
    buttons = [
        [InlineKeyboardButton(text="🍔 Oziq-ovqat", callback_data="cat:Oziq-ovqat"), InlineKeyboardButton(text="🚕 Transport", callback_data="cat:Transport")],
        [InlineKeyboardButton(text="🛍 Xaridlar", callback_data="cat:Xaridlar"), InlineKeyboardButton(text="💊 Sog'liq", callback_data="cat:Sog‘liq")],
        [InlineKeyboardButton(text="📚 Ta’lim", callback_data="cat:Ta’lim"), InlineKeyboardButton(text="🏠 Uy-ro'zg'or", callback_data="cat:Uy-ro‘zg‘or")],
        [InlineKeyboardButton(text="🎉 Ko'ngilochar", callback_data="cat:Ko‘ngilochar"), InlineKeyboardButton(text="📦 Boshqa", callback_data="cat:Boshqa")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_expense")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# =====================================================================
# YORDAMCHI FUNKSIYALAR
# =====================================================================

def safe_html(value) -> str:
    """HTML rejimida user qiymatlarini xavfsiz chiqarish."""
    return html_escape(str(value or ""), quote=False)


def get_user_from_telegram(db, telegram_id: int):
    """Telegram foydalanuvchisiga tegishli User obyektini olish."""
    return crud.get_user_by_telegram_id(db, telegram_id)


async def delete_sensitive_message(message: types.Message) -> bool:
    """Parol saqlangan xabarni o'chiradi; o'chmasa parolni qayta ishlamaydi."""
    try:
        await message.delete()
        return True
    except Exception as exc:
        logger.warning(
            "Sensitive Telegram message could not be deleted (chat_id=%s, message_id=%s): %s",
            message.chat.id,
            message.message_id,
            exc,
        )
        try:
            await message.answer(
                "⚠️ Xavfsizlik sababli parol yuborilgan xabarni o'chira olmadim. "
                "Parol qayta ishlanmadi. Xabarni o'zingiz o'chiring va akkauntni "
                "ulash uchun /link buyrug'idan foydalaning."
            )
        except Exception:
            pass
        return False


# =====================================================================
# BOT BUYRUQLARI VA HANDLERLAR
# =====================================================================

dp = Dispatcher(storage=MemoryStorage())


@dp.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    tg_user = message.from_user
    db = SessionLocal()
    try:
        # Telegram foydalanuvchisini telegram_users jadvalida qayd etish
        crud.get_or_create_telegram_user(
            db,
            telegram_id=tg_user.id,
            username=tg_user.username,
            first_name=tg_user.first_name,
            last_name=tg_user.last_name
        )
        user = get_user_from_telegram(db, tg_user.id)

        if user:
            text = (
                f"Assalomu alaykum, <b>{safe_html(user.name)}</b>!\n\n"
                f"<b>Daily_expenses</b> Telegram botiga xush kelibsiz! 🚀\n"
                f"Sizning hisobingiz Flutter mobil ilovasi bilan ulangan.\n\n"
                f"💡 <b>Imkoniyatlar:</b>\n"
                f"• Pastdagi tugmalar orqali xarajat kiritish\n"
                f"• Tezkor matn orqali: masalan <code>25000 tushlik</code> yoki <code>50000 benzin</code>\n"
                f"• AI orqali har bir xarajat tahlili va sog'liq ogohlantirishlari\n"
                f"• Kunlik, haftalik va oylik hisobotlar"
            )
            await message.answer(text, reply_markup=get_main_keyboard(is_linked=True), parse_mode="HTML")
        else:
            text = (
                f"Assalomu alaykum, <b>{safe_html(tg_user.first_name)}</b>!\n\n"
                f"<b>Daily_expenses</b> botiga xush kelibsiz!\n"
                f"Bu bot Flutter mobil ilovangiz bilan sinxron ishlaydi.\n\n"
                f"Akkauntingizni ulash uchun quyidagi usullardan birini tanlang:\n\n"
                f"1️⃣ <b>Ulanish kodi orqali:</b>\n"
                f"Pastdagi <b>🔗 Mobil ilovaga ulash</b> tugmasini bosing va 6 xonali kodni mobil ilovangizda kiriting.\n\n"
                f"2️⃣ <b>Mavjud akkauntni ulash:</b>\n"
                f"<code>/login email PAROL</code> (parol yozilgan xabar avtomatik o'chiriladi)\n\n"
                f"3️⃣ <b>Telegram orqali ro'yxatdan o'tish:</b>\n"
                f"<code>/register Ismingiz email PAROL</code> (parol yozilgan xabar avtomatik o'chiriladi)"
            )
            await message.answer(text, reply_markup=get_main_keyboard(is_linked=False), parse_mode="HTML")
    finally:
        db.close()


@dp.message(Command("help"))
@dp.message(F.text == "❓ Yordam")
async def cmd_help(message: types.Message):
    text = (
        "📖 <b>Botdan foydalanish bo'yicha yo'riqnoma:</b>\n\n"
        "🔹 <b>Xarajat kiritish:</b>\n"
        "• <b>Tugma orqali:</b> '➕ Xarajat qo'shish' tugmasi\n"
        "• <b>Tezkor rejim:</b> To'g'ridan-to'g'ri xabar yuboring:\n"
        "  <code>15000 tushlik</code>\n"
        "  <code>60000 benzin zapravka</code>\n"
        "  <code>25000 dori apteka</code>\n"
        "  <code>30000 kitob</code>\n\n"
        "🔹 <b>Hisobotlar:</b>\n"
        "• /daily — Bugungi kunlik xarajatlar\n"
        "• /weekly — Haftalik hisobot\n"
        "• /monthly — Oylik to'liq hisobot\n\n"
        "🔹 <b>Sun'iy intellekt (AI):</b>\n"
        "• /ai — Oylik moliyaviy tahlil va tejash maslahatlari\n"
        "• /ask &lt;savol&gt; — Masalan: <code>/ask qancha pulim qoldi?</code>\n\n"
        "🔹 <b>Akkauntni boshqarish:</b>\n"
        "• /link — Mobil ilovaga ulash uchun 6 xonali kod olish\n"
        "• /login email PAROL — Mavjud akkauntni ulash (parol xabari avtomatik o'chiriladi)\n"
        "• /register ism email PAROL — Ro'yxatdan o'tish (parol xabari avtomatik o'chiriladi)\n"
        "• /unlink — Bog'lanishni bekor qilish"
    )
    await message.answer(text, parse_mode="HTML")


# =====================================================================
# BOG'LASH VA AUTENTIFIKATSIYA HANDLERLARI
# =====================================================================

@dp.message(Command("link"))
@dp.message(F.text == "🔗 Mobil ilovaga ulash")
async def cmd_link(message: types.Message):
    db = SessionLocal()
    try:
        code = crud.generate_telegram_link_code(db, message.from_user.id)
        text = (
            f"🔑 <b>Sizning bir martalik ulanish kodingiz:</b>\n\n"
            f"👉 <code>{code}</code> 👈\n\n"
            f"📲 <b>Ulash tartibi:</b>\n"
            f"1. Daily_expenses mobil ilovasini oching.\n"
            f"2. Profil (Sozlamalar) -> 'Telegram ulash' bo'limiga kiring.\n"
            f"3. Ushbu <b>{code}</b> kodini kiriting va 'Tasdiqlash' tugmasini bosing.\n\n"
            f"Shundan so'ng ilova va botdagi barcha ma'lumotlaringiz bir lahzada birlashadi!"
        )
        await message.answer(text, parse_mode="HTML")
    finally:
        db.close()


@dp.message(Command("login"))
async def cmd_login(message: types.Message):
    # Parol chat tarixida qolmasligi uchun xabarni avval o'chiramiz.
    if not await delete_sensitive_message(message):
        return

    parts = message.text.strip().split()
    if len(parts) != 3:
        await message.answer(
            "⚠️ Format noto'g'ri. Quyidagicha yuboring: <code>/login email PAROL</code>.\n"
            "Parol yozilgan xabar tekshirishdan oldin avtomatik o'chiriladi.",
            parse_mode="HTML"
        )
        return

    email, password = parts[1].lower().strip(), parts[2]
    db = SessionLocal()
    try:
        user = crud.get_user_by_email(db, email)
        from auth import verify_password
        if not user or not verify_password(password, user.password_hash):
            await message.answer("❌ Email yoki parol noto'g'ri! Iltimos, qaytadan tekshiring.")
            return

        crud.link_telegram_direct(db, user_id=user.id, telegram_id=message.from_user.id)
        await message.answer(
            f"✅ Tabriklaymiz, <b>{safe_html(user.name)}</b>! Akkauntingiz muvaffaqiyatli bog'landi.\n"
            f"Endi bot orqali kiritgan xarajatlaringiz Flutter ilovangizda darhol aks etadi.",
            reply_markup=get_main_keyboard(is_linked=True),
            parse_mode="HTML"
        )
    finally:
        db.close()


@dp.message(Command("register"))
async def cmd_register(message: types.Message):
    # /register xabarida parol bor; avval xabarni chatdan o'chiramiz.
    if not await delete_sensitive_message(message):
        return

    parts = message.text.strip().split()
    if len(parts) < 4:
        await message.answer(
            "⚠️ Format noto'g'ri. Quyidagicha yuboring: "
            "<code>/register Ismingiz email PAROL</code>.\n"
            "Parol yozilgan xabar tekshirishdan oldin avtomatik o'chiriladi.",
            parse_mode="HTML"
        )
        return

    name = parts[1]
    email = parts[2].lower()
    password = parts[3]

    if len(password) < 6:
        await message.answer("⚠️ Parol kamida 6 ta belgidan iborat bo'lishi kerak!")
        return

    db = SessionLocal()
    try:
        existing = crud.get_user_by_email(db, email)
        if existing:
            await message.answer("⚠️ Bu email bilan akkaunt mavjud. /login buyrug'i orqali kiring.")
            return

        user_in = schemas.UserRegister(name=name, email=email, password=password)
        new_user = crud.create_user(db, user_in)
        crud.link_telegram_direct(db, user_id=new_user.id, telegram_id=message.from_user.id)

        await message.answer(
            f"🎉 Yangi akkaunt muvaffaqiyatli ochildi va Telegram boti bilan ulandi!\n\n"
            f"👤 Ism: <b>{safe_html(new_user.name)}</b>\n"
            f"📧 Email: <code>{safe_html(new_user.email)}</code>\n\n"
            f"Mobil ilovaga ham ushbu email va parol bilan kirishingiz mumkin.",
            reply_markup=get_main_keyboard(is_linked=True),
            parse_mode="HTML"
        )
    finally:
        db.close()


@dp.message(Command("unlink"))
async def cmd_unlink(message: types.Message):
    db = SessionLocal()
    try:
        user = get_user_from_telegram(db, message.from_user.id)
        if not user:
            await message.answer("Sizning Telegram akkauntingiz hech qanday hisobga ulanmagan.")
            return

        crud.unlink_telegram(db, user_id=user.id)
        await message.answer(
            "Akkaunt Telegramdan uzildi. Qayta ulash uchun /link buyrug'idan foydalaning.",
            reply_markup=get_main_keyboard(is_linked=False)
        )
    finally:
        db.close()


@dp.message(F.text == "⚡️ Yangi akkaunt ochish")
async def start_quick_register(message: types.Message, state: FSMContext):
    await state.set_state(QuickRegisterState.waiting_for_name)
    await message.answer("Ismingizni kiriting:")


@dp.message(QuickRegisterState.waiting_for_name)
async def process_reg_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(QuickRegisterState.waiting_for_email)
    await message.answer("Email manzilingizni kiriting (masalan: ali@gmail.com):")


@dp.message(QuickRegisterState.waiting_for_email)
async def process_reg_email(message: types.Message, state: FSMContext):
    email = message.text.strip().lower()
    if "@" not in email or "." not in email:
        await message.answer("⚠️ Yaroqsiz email manzili! Iltimos, to'g'ri email kiriting:")
        return
    await state.update_data(email=email)
    await state.set_state(QuickRegisterState.waiting_for_password)
    await message.answer("Parol kiriting (kamida 6 ta belgi):")


@dp.message(QuickRegisterState.waiting_for_password)
async def process_reg_pass(message: types.Message, state: FSMContext):
    # Parol yozilgan xabarni FSMda ishlatishdan oldin o'chirishga harakat qilamiz.
    if not await delete_sensitive_message(message):
        await state.clear()
        return

    pwd = message.text.strip()
    if len(pwd) < 6:
        await message.answer("⚠️ Parol kamida 6 ta belgi bo'lishi kerak. Qaytadan kiriting:")
        return

    data = await state.get_data()
    await state.clear()

    db = SessionLocal()
    try:
        existing = crud.get_user_by_email(db, data["email"])
        if existing:
            await message.answer("⚠️ Bu email allaqachon mavjud! Mavjud akkauntni ulash uchun /login buyrug'idan foydalaning.")
            return

        user_in = schemas.UserRegister(name=data["name"], email=data["email"], password=pwd)
        new_user = crud.create_user(db, user_in)
        crud.link_telegram_direct(db, user_id=new_user.id, telegram_id=message.from_user.id)

        await message.answer(
            f"🎉 Tabriklaymiz, <b>{safe_html(new_user.name)}</b>! Akkauntingiz muvaffaqiyatli ochildi va Telegram boti bilan ulandi!\n"
            f"Email: <code>{safe_html(new_user.email)}</code>",
            reply_markup=get_main_keyboard(is_linked=True),
            parse_mode="HTML"
        )
    finally:
        db.close()


# =====================================================================
# XARAJAT QO'SHISH (FSM DIALOG VA TEZKOR MATN)
# =====================================================================

@dp.message(Command("add"))
@dp.message(F.text == "➕ Xarajat qo'shish")
async def start_add_expense(message: types.Message, state: FSMContext):
    db = SessionLocal()
    try:
        user = get_user_from_telegram(db, message.from_user.id)
        if not user:
            await message.answer(
                "⚠️ Avval hisobingizni ulang yoki yangi akkaunt oching!\n"
                "Buyruq: /link (mavjud akkauntni ulash uchun /login ham ishlaydi)",
                reply_markup=get_main_keyboard(is_linked=False)
            )
            return

        await state.set_state(ExpenseState.waiting_for_category)
        await message.answer("Xarajat toifasini tanlang:", reply_markup=get_categories_keyboard())
    finally:
        db.close()


@dp.callback_query(F.data == "cancel_expense")
async def cancel_expense_callback(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Xarajat kiritish bekor qilindi.")
    await callback.answer()


@dp.callback_query(F.data.startswith("cat:"))
async def process_category_callback(callback: types.CallbackQuery, state: FSMContext):
    cat_name = callback.data.split("cat:", 1)[1]
    await state.update_data(category_name=cat_name)
    await state.set_state(ExpenseState.waiting_for_amount)
    await callback.message.edit_text(f"Toifa tanlandi: <b>{safe_html(cat_name)}</b>\n\nXarajat summasini kiriting (masalan: <code>35000</code>):", parse_mode="HTML")
    await callback.answer()


@dp.message(ExpenseState.waiting_for_amount)
async def process_amount(message: types.Message, state: FSMContext):
    clean_text = message.text.replace(" ", "").replace(",", "").replace("so'm", "").replace("som", "").strip()
    try:
        amount = float(clean_text)
        if amount <= 0:
            raise ValueError()
    except ValueError:
        await message.answer("⚠️ Iltimos, musbat son kiriting (masalan: <code>25000</code>):", parse_mode="HTML")
        return

    await state.update_data(amount=amount)
    await state.set_state(ExpenseState.waiting_for_description)
    await message.answer(
        "Xarajat uchun izoh / mahsulot nomini kiriting (masalan: <i>Tushlik va choy</i>):\n"
        "Yoki o'tkazib yuborish uchun <code>/skip</code> deb yozing:",
        parse_mode="HTML"
    )


@dp.message(ExpenseState.waiting_for_description)
async def process_description(message: types.Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()

    description = None if message.text.strip().lower() == "/skip" else message.text.strip()
    cat_name = data.get("category_name", "Boshqa")
    amount = data["amount"]

    db = SessionLocal()
    try:
        user = get_user_from_telegram(db, message.from_user.id)
        if not user:
            await message.answer("Foydalanuvchi topilmadi.")
            return

        cat = crud.get_category_by_name(db, cat_name)
        if not cat:
            cat = crud.get_category_by_name(db, "Boshqa")

        expense_in = schemas.ExpenseCreate(
            category_id=cat.id if cat else 1,
            amount=amount,
            product_name=description,
            description=description,
            expense_date=date.today()
        )
        expense = crud.create_expense(db, user_id=user.id, expense_in=expense_in)

        # AI tahlilini amalga oshirish (Task 6 talabi)
        try:
            ai_res = ai_service.analyze_expense(db, expense_id=expense.id, user_id=user.id)
        except Exception as ai_exc:
            logger.exception("Manual expense AI analysis failed: %s", ai_exc)
            ai_res = None

        # Natijani xabarda chiroyli ko'rsatish
        msg_parts = [
            "✅ <b>Xarajat muvaffaqiyatli saqlandi!</b>\n",
            f"💵 <b>Summa:</b> {amount:,.0f} so'm",
            f"📂 <b>Kategoriya:</b> {safe_html(cat_name)}",
        ]
        if description:
            msg_parts.append(f"📝 <b>Izoh:</b> {safe_html(description)}")

        if ai_res:
            msg_parts.append("\n<b>🤖 AI Tahlili:</b>")
            msg_parts.append(f"• <b>Zarurlik:</b> {safe_html(ai_res.necessity)}")
            msg_parts.append(f"• <b>Daraja:</b> {safe_html(ai_res.classification)}")
            if ai_res.health_warning:
                msg_parts.append(f"• {safe_html(ai_res.health_warning)}")
            if ai_res.recommendation:
                msg_parts.append(f"• 💡 <i>Tavsiya:</i> {safe_html(ai_res.recommendation)}")
        else:
            msg_parts.append("\n🤖 AI tahlili hozir bajarilmadi. Xarajat saqlandi.")

        await message.answer("\n".join(msg_parts), reply_markup=get_main_keyboard(is_linked=True), parse_mode="HTML")
    finally:
        db.close()


# =====================================================================
# SMART TEZKOR XARAJAT KIRITISH (QUICK TEXT ENTRY: "25000 tushlik")
# =====================================================================

QUICK_EXPENSE_PATTERN = re.compile(r"^(\d+(?:[\s,.]\d{3})*(?:\.\d+)?)\s*(?:so['‘`]?m)?\s+(.+)$", re.IGNORECASE)

def detect_category_by_keywords(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ["osh", "lagmon", "lavash", "burger", "shashlik", "choy", "non", "ovqat", "tushlik", "kechki", "nonushta", "bozor", "gosht", "sut", "suv", "cola", "fanta", "qahva", "coffee"]):
        return "Oziq-ovqat"
    if any(k in t for k in ["benzin", "metan", "propan", "zapravka", "taksi", "yandex", "avtobus", "metro", "moy", "yol", "yo'l", "zapchast"]):
        return "Transport"
    if any(k in t for k in ["dori", "apteka", "doktor", "vrach", "shifoxona", "tahlil", "vitamin", "ukol"]):
        return "Sog‘liq"
    if any(k in t for k in ["kitob", "kurs", "daftar", "qalam", "o'qish", "repetitor", "kontrakt", "talim", "ta'lim"]):
        return "Ta’lim"
    if any(k in t for k in ["ijara", "kommunal", "gaz", "svet", "suv", "elektr", "kvartira", "remont", "tozalash"]):
        return "Uy-ro‘zg‘or"
    if any(k in t for k in ["kino", "klub", "oyin", "konsert", "dam", "park", "bilyard", "futbol"]):
        return "Ko‘ngilochar"
    if any(k in t for k in ["paynet", "megabayt", "tarif", "internet", "wi-fi", "aloqa", "telefon"]):
        return "Aloqa"
    if any(k in t for k in ["shim", "koylak", "ko'ylak", "krossovka", "oyoq", "kiyim", "kurtka"]):
        return "Kiyim-kechak"
    return "Xaridlar"


@dp.message(F.text & ~F.text.startswith("/"))
async def handle_quick_expense(message: types.Message, state: FSMContext):
    # Agar bot boshqa FSM holatida bo'lsa, o'tkazib yuborish
    current_state = await state.get_state()
    if current_state is not None:
        return

    text = message.text.strip()

    # Oddiy tugmalar bilan bosilgan bo'lsa
    if text == "📋 Xarajatlar ro'yxati":
        await cmd_expenses_list(message)
        return
    elif text == "📅 Kunlik hisobot":
        await cmd_daily(message)
        return
    elif text == "📊 Haftalik hisobot":
        await cmd_weekly(message)
        return
    elif text == "🗓 Oylik hisobot":
        await cmd_monthly(message)
        return
    elif text == "🤖 AI Tahlil":
        await cmd_ai(message)
        return
    elif text == "👤 Hisobim / Profil":
        await cmd_profile(message)
        return

    # "25000 tushlik" formatini aniqlash
    match = QUICK_EXPENSE_PATTERN.match(text)
    if not match:
        return

    raw_amt = match.group(1).replace(" ", "").replace(",", "")
    desc = match.group(2).strip()

    try:
        amount = float(raw_amt)
        if amount <= 0:
            return
    except ValueError:
        return

    db = SessionLocal()
    try:
        user = get_user_from_telegram(db, message.from_user.id)
        if not user:
            await message.answer(
                "⚠️ Sizning Telegram akkauntingiz ulanmagan.\n"
                "Ulash uchun /link buyrug'idan foydalaning. Mavjud akkaunt uchun /login ham mavjud."
            )
            return

        cat_name = detect_category_by_keywords(desc)
        cat = crud.get_category_by_name(db, cat_name)
        if not cat:
            cat = crud.get_category_by_name(db, "Boshqa")

        expense_in = schemas.ExpenseCreate(
            category_id=cat.id if cat else 1,
            amount=amount,
            product_name=desc,
            description=desc,
            expense_date=date.today()
        )
        expense = crud.create_expense(db, user_id=user.id, expense_in=expense_in)
        try:
            ai_res = ai_service.analyze_expense(db, expense_id=expense.id, user_id=user.id)
        except Exception as ai_exc:
            logger.exception("Quick expense AI analysis failed: %s", ai_exc)
            ai_res = None

        msg_parts = [
            "⚡️ <b>Tezkor xarajat qabul qilindi!</b>\n",
            f"💵 <b>Summa:</b> {amount:,.0f} so'm",
            f"📂 <b>Kategoriya:</b> {safe_html(cat_name)}",
            f"📝 <b>Izoh:</b> {safe_html(desc)}",
            "\n<b>🤖 AI Tahlili:</b>",
        ]
        if ai_res:
            msg_parts.extend([f"• <b>Zarurligi:</b> {safe_html(ai_res.necessity)}", f"• <b>Daraja:</b> {safe_html(ai_res.classification)}"])
            if ai_res.health_warning:
                msg_parts.append(f"• {safe_html(ai_res.health_warning)}")
            if ai_res.recommendation:
                msg_parts.append(f"• 💡 <i>Tavsiya:</i> {safe_html(ai_res.recommendation)}")
        else:
            msg_parts.append("\n🤖 AI tahlili hozir bajarilmadi. Xarajat saqlandi.")

        await message.answer("\n".join(msg_parts), parse_mode="HTML")
    finally:
        db.close()


# =====================================================================
# XARAJATLARNI KO'RISH (LIST EXPENSES)
# =====================================================================

@dp.message(Command("expenses"))
async def cmd_expenses_list(message: types.Message):
    db = SessionLocal()
    try:
        user = get_user_from_telegram(db, message.from_user.id)
        if not user:
            await message.answer("⚠️ Avval akkauntingizni ulang: /link")
            return

        items = crud.get_expenses(db, user_id=user.id, limit=7)
        if not items:
            await message.answer("Sizda hali xarajatlar mavjud emas. '➕ Xarajat qo'shish' orqali yangi xarajat kiriting.")
            return

        msg_lines = ["📋 <b>So'nggi xarajatlaringiz:</b>\n"]
        for idx, e in enumerate(items, 1):
            cat_name = safe_html(e.category.name) if e.category else "Boshqa"
            desc = f" ({safe_html(e.description)})" if e.description else ""
            msg_lines.append(f"{idx}. <b>{e.amount:,.0f} so'm</b> — {cat_name}{desc} | <i>{e.expense_date}</i>")

        msg_lines.append("\nBatafsil tahlil va boshqaruv uchun Flutter ilovasidan yoki /ai buyrug'idan foydalaning.")
        await message.answer("\n".join(msg_lines), parse_mode="HTML")
    finally:
        db.close()


# =====================================================================
# HISOBOTLAR (KUNLIK, HAFTALIK, OYLIK)
# =====================================================================

@dp.message(Command("daily"))
async def cmd_daily(message: types.Message):
    db = SessionLocal()
    try:
        user = get_user_from_telegram(db, message.from_user.id)
        if not user:
            await message.answer("⚠️ Avval akkauntingizni ulang: /link")
            return

        stat = crud.get_period_statistics(db, user_id=user.id, period_type="daily")
        lines = [
            f"📅 <b>Bugungi kunlik hisobot ({stat.end_date}):</b>\n",
            f"🔴 <b>Jami xarajat:</b> {stat.total_expense:,.0f} so'm",
            f"🔢 <b>Xarajatlar soni:</b> {stat.expense_count} ta"
        ]

        if stat.category_breakdown:
            lines.append("\n<b>Kategoriyalar bo'yicha:</b>")
            for c in stat.category_breakdown:
                lines.append(f"• {safe_html(c.category_name)}: {c.total_amount:,.0f} so'm ({c.percentage}%)")
        else:
            lines.append("\nBugun hali xarajat qilinmadi.")

        await message.answer("\n".join(lines), parse_mode="HTML")
    finally:
        db.close()


@dp.message(Command("weekly"))
async def cmd_weekly(message: types.Message):
    db = SessionLocal()
    try:
        user = get_user_from_telegram(db, message.from_user.id)
        if not user:
            await message.answer("⚠️ Avval akkauntingizni ulang: /link")
            return

        stat = crud.get_period_statistics(db, user_id=user.id, period_type="weekly")
        lines = [
            f"📊 <b>Haftalik hisobot ({stat.start_date} — {stat.end_date}):</b>\n",
            f"🔴 <b>Jami xarajat:</b> {stat.total_expense:,.0f} so'm",
            f"🟢 <b>Jami daromad:</b> {stat.total_income:,.0f} so'm",
            f"💰 <b>Sof jamg'arma:</b> {stat.net_savings:,.0f} so'm",
            f"🔢 <b>Xarajatlar soni:</b> {stat.expense_count} ta"
        ]

        if stat.category_breakdown:
            lines.append("\n<b>Eng ko'p sarflangan sohalar:</b>")
            for c in stat.category_breakdown[:4]:
                lines.append(f"• {safe_html(c.category_name)}: {c.total_amount:,.0f} so'm ({c.percentage}%)")

        await message.answer("\n".join(lines), parse_mode="HTML")
    finally:
        db.close()


@dp.message(Command("monthly"))
async def cmd_monthly(message: types.Message):
    db = SessionLocal()
    try:
        user = get_user_from_telegram(db, message.from_user.id)
        if not user:
            await message.answer("⚠️ Avval akkauntingizni ulang: /link")
            return

        report = crud.get_monthly_report(db, user_id=user.id)
        lines = [
            f"🗓 <b>{report.month} oyi uchun to'liq hisobot:</b>\n",
            f"🔴 <b>Jami xarajat:</b> {report.total_expense:,.0f} so'm",
            f"🟢 <b>Jami daromad:</b> {report.total_income:,.0f} so'm",
            f"💰 <b>Jamg'arma:</b> {report.net_savings:,.0f} so'm",
            f"🔢 <b>Xarajatlar soni:</b> {report.expense_count} ta"
        ]

        if report.top_spending_category:
            lines.append(f"🏆 <b>Eng katta xarajat:</b> {safe_html(report.top_spending_category)}")

        if report.category_breakdown:
            lines.append("\n<b>Toifalar bo'yicha taqsimot:</b>")
            for c in report.category_breakdown[:5]:
                lines.append(f"• {safe_html(c.category_name)}: {c.total_amount:,.0f} so'm ({c.percentage}%)")

        await message.answer("\n".join(lines), parse_mode="HTML")
    finally:
        db.close()


# =====================================================================
# AI MODULI BILAN INTEGRATSIYA (AI TAHLIL VA SAVOL-JAVOB)
# =====================================================================

@dp.message(Command("ai"))
async def cmd_ai(message: types.Message):
    db = SessionLocal()
    try:
        user = get_user_from_telegram(db, message.from_user.id)
        if not user:
            await message.answer("⚠️ Avval akkauntingizni ulang: /link")
            return

        await message.answer("🤖 AI tahlil o'tkazilmoqda, iltimos kuting...")
        analysis = ai_service.analyze_user_finances(db, user_id=user.id)

        lines = [
            f"🤖 <b>Sun'iy intellekt (AI) Moliyaviy Tahlili ({safe_html(analysis.month)}):</b>\n",
            f"📝 <b>Xulosa:</b> {safe_html(analysis.summary_advice)}\n",
        ]

        if analysis.category_insights:
            lines.append("📊 <b>Kategoriyalar bo'yicha maslahatlar:</b>")
            for ins in analysis.category_insights[:3]:
                lines.append(f"• <b>{safe_html(ins.category)}:</b> {safe_html(ins.advice)}")

        if analysis.saving_tips:
            lines.append("\n💡 <b>Tejash qoidalari:</b>")
            for tip in analysis.saving_tips:
                lines.append(f"✅ {safe_html(tip)}")

        await message.answer("\n".join(lines), parse_mode="HTML")
    finally:
        db.close()


@dp.message(Command("ask"))
async def cmd_ask(message: types.Message):
    parts = message.text.strip().split(maxsplit=1)
    if len(parts) < 2:
        await message.answer(
            "Savolingizni kiriting. Masalan:\n"
            "<code>/ask qancha pulim qoldi?</code>\n"
            "<code>/ask qanday tejashim mumkin?</code>",
            parse_mode="HTML"
        )
        return

    question = parts[1]
    db = SessionLocal()
    try:
        user = get_user_from_telegram(db, message.from_user.id)
        if not user:
            await message.answer("⚠️ Avval akkauntingizni ulang: /link")
            return

        res = ai_service.answer_financial_question(db, user_id=user.id, question=question)
        await message.answer(f"🤖 <b>AI Javobi:</b>\n\n{safe_html(res.answer)}", parse_mode="HTML")
    finally:
        db.close()


# =====================================================================
# HISOB VA PROFIL MA'LUMOTLARI
# =====================================================================

@dp.message(Command("profile"))
async def cmd_profile(message: types.Message):
    db = SessionLocal()
    try:
        user = get_user_from_telegram(db, message.from_user.id)
        if not user:
            await message.answer(
                "Sizning Telegram akkauntingiz mobil ilova bilan bog'lanmagan.\n"
                "Ulash uchun /link buyrug'ini yuboring. Mavjud akkaunt uchun /login ham mavjud."
            )
            return

        dashboard = crud.get_dashboard(db, user_id=user.id)
        lines = [
            f"👤 <b>Foydalanuvchi profili:</b>\n",
            f"• <b>Ism:</b> {safe_html(user.name)}",
            f"• <b>Email:</b> {safe_html(user.email)}",
            f"• <b>Telegram ID:</b> <code>{message.from_user.id}</code>",
            f"• <b>Holat:</b> 🟢 Mobil ilovaga ulangan\n",
            f"💰 <b>Joriy balans:</b> {dashboard.current_balance:,.0f} so'm",
            f"🔴 <b>Bugungi xarajat:</b> {dashboard.today_expense:,.0f} so'm",
            f"🗓 <b>Oylik xarajat:</b> {dashboard.month_expense:,.0f} so'm",
            f"🟢 <b>Oylik daromad:</b> {dashboard.month_income:,.0f} so'm"
        ]
        await message.answer("\n".join(lines), parse_mode="HTML")
    finally:
        db.close()


# =====================================================================
# BOTNI ISHGA TUSHIRISH FUNKSIYASI
# =====================================================================

async def start_bot():
    if not BOT_TOKEN:
        logger.warning(
            "⚠️ BOT_TOKEN topilmadi! .env faylida BOT_TOKEN=sizning_bot_tokeningiz ni belgilang.\n"
            "Bot ishga tushirilmadi, faqat FastAPI serveri ishlaydi."
        )
        return

    bot = Bot(token=BOT_TOKEN)
    logger.info("🤖 Telegram bot muvaffaqiyatli ishga tushdi!")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    if not BOT_TOKEN:
        print("\n" + "=" * 60)
        print("DIQQAT: .env faylida BOT_TOKEN belgilanmagan!")
        print("Telegram botdan foydalanish uchun @BotFather orqali token oling")
        print("va uni .env fayliga BOT_TOKEN=token shaklida kiriting.")
        print("=" * 60 + "\n")
    else:
        asyncio.run(start_bot())
