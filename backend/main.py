from contextlib import asynccontextmanager
from datetime import date
import re
from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
import os

import models
import schemas
import crud
import ai_service
from database import engine, Base, get_db
from auth import (
    create_access_token,
    verify_password,
    get_current_user
)


# =====================================================================
# LIFESPAN & INITIALIZATION
# =====================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.getenv("TESTING") == "1":
        from test_database import test_engine, TestSessionLocal, create_test_tables

        create_test_tables()
        db = TestSessionLocal()
    else:
        Base.metadata.create_all(bind=engine)
        db = next(get_db())

    try:
        crud.seed_categories(db)
    finally:
        db.close()

    yield


app = FastAPI(
    title="Daily Expenses API",
    description=(
        "Daily_expenses loyihasi uchun Backend REST API.\n"
        "Flutter mobil ilovasi, MySQL ma'lumotlar bazasi, AI moduli va Telegram botni birlashtiruvchi server.\n"
        "Texnik topshiriq va 2-odam vazifasi asosida ishlab chiqilgan."
    ),
    version="2.0.0",
    lifespan=lifespan
)

# CORS middleware (Flutter mobil ilovasi va veb integratsiya uchun)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================================
# 1. UMUMIY (GENERAL)
# =====================================================================

@app.get("/", tags=["General"])
def home():
    return {
        "project": "Daily_expenses",
        "role": "2-odam: Backend & Telegram bot",
        "status": "online",
        "database": "MySQL",
        "docs": "/docs",
        "version": "2.0.0"
    }


@app.get("/health", tags=["General"])
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception:
        raise HTTPException(status_code=503, detail="Database connection failed")


# =====================================================================
# 2. AUTENTIFIKATSIYA VA FOYDALANUVCHILAR (POST /auth/register, /auth/login)
# =====================================================================

@app.post(
    "/auth/register",
    response_model=schemas.Token,
    status_code=status.HTTP_201_CREATED,
    tags=["Auth"]
)
@app.post(
    "/api/auth/register",
    response_model=schemas.Token,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False
)
def register(user_in: schemas.UserRegister, db: Session = Depends(get_db)):
    """Yangi foydalanuvchini ro'yxatdan o'tkazish va JWT token qaytarish."""
    existing = crud.get_user_by_email(db, user_in.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ushbu email bilan foydalanuvchi allaqachon ro'yxatdan o'tgan"
        )
    user = crud.create_user(db, user_in)
    token = create_access_token({"sub": str(user.id)})
    return schemas.Token(
        access_token=token,
        token_type="bearer",
        user_id=user.id,
        name=user.name,
        email=user.email
    )


@app.post(
    "/auth/login",
    response_model=schemas.Token,
    tags=["Auth"]
)
@app.post(
    "/api/auth/login",
    response_model=schemas.Token,
    include_in_schema=False
)
def login(credentials: schemas.UserLogin, db: Session = Depends(get_db)):
    """Email va parol orqali tizimga kirish (JWT token olish)."""
    user = crud.get_user_by_email(db, credentials.email)
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email yoki parol noto'g'ri",
            headers={"WWW-Authenticate": "Bearer"}
        )
    token = create_access_token({"sub": str(user.id)})
    return schemas.Token(
        access_token=token,
        token_type="bearer",
        user_id=user.id,
        name=user.name,
        email=user.email
    )


@app.post(
    "/auth/telegram-login",
    response_model=schemas.Token,
    tags=["Auth"]
)
@app.post(
    "/api/auth/telegram-login",
    response_model=schemas.Token,
    include_in_schema=False
)
def telegram_login(req: schemas.TelegramLoginRequest, db: Session = Depends(get_db)):
    """Telegram orqali tizimga kirish (bog'langan akkaunt uchun JWT olish)."""
    user = crud.get_user_by_telegram_id(db, req.telegram_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ushbu Telegram akkauntga bog'langan foydalanuvchi topilmadi. Avval botda hisobingizni bog'lang."
        )
    token = create_access_token({"sub": str(user.id)})
    return schemas.Token(
        access_token=token,
        token_type="bearer",
        user_id=user.id,
        name=user.name,
        email=user.email
    )


@app.post(
    "/auth/link-telegram",
    response_model=schemas.TelegramLinkResponse,
    tags=["Auth"]
)
@app.post(
    "/api/auth/link-telegram",
    response_model=schemas.TelegramLinkResponse,
    include_in_schema=False
)
def link_telegram(
    req: schemas.TelegramLinkRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Telegram botdan olingan 6 xonali ulanish kodi orqali akkauntni Telegram bilan bog'lash."""
    success, msg, tg_u = crud.link_telegram_by_code(db, user_id=current_user.id, link_code=req.link_code)
    if not success:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)
    return schemas.TelegramLinkResponse(
        success=True,
        message=msg,
        telegram_id=tg_u.telegram_id if tg_u else None,
        telegram_username=tg_u.username if tg_u else None
    )


@app.get(
    "/auth/me",
    response_model=schemas.UserResponse,
    tags=["Auth"]
)
@app.get(
    "/api/auth/me",
    response_model=schemas.UserResponse,
    include_in_schema=False
)
def get_me(current_user: models.User = Depends(get_current_user)):
    """Joriy tizimga kirgan foydalanuvchi profilini ko'rish."""
    return current_user


@app.put(
    "/auth/profile",
    response_model=schemas.UserResponse,
    tags=["Auth"]
)
@app.put(
    "/api/auth/profile",
    response_model=schemas.UserResponse,
    include_in_schema=False
)
def update_profile(
    profile_in: schemas.UserProfileUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Profil ma'lumotlarini (ism, parol) yangilash."""
    return crud.update_user_profile(db, current_user, profile_in)


# =====================================================================
# 3. KATEGORIYALAR (GET /categories/)
# =====================================================================

@app.get(
    "/categories/",
    response_model=list[schemas.CategoryResponse],
    tags=["Categories"]
)
@app.get(
    "/categories",
    response_model=list[schemas.CategoryResponse],
    include_in_schema=False
)
@app.get(
    "/api/categories",
    response_model=list[schemas.CategoryResponse],
    include_in_schema=False
)
def list_categories(
    type: str | None = Query(None, description="'expense' yoki 'income'"),
    db: Session = Depends(get_db)
):
    """Barcha xarajat va daromad kategoriyalari ro'yxati."""
    return crud.get_categories(db, cat_type=type)


# =====================================================================
# 4. XARAJATLARNI BOSHQARISH (POST /expenses/, GET /expenses/, PATCH, DELETE)
# =====================================================================

def _format_expense_response(e: models.Expense) -> schemas.ExpenseResponse:
    ai_resp = None
    if e.ai_analysis:
        ai_resp = schemas.AIAnalysisResponse(
            id=e.ai_analysis.id,
            expense_id=e.ai_analysis.expense_id,
            user_id=e.ai_analysis.user_id,
            product_name=e.ai_analysis.product_name,
            classification=e.ai_analysis.classification,
            price=e.ai_analysis.price,
            category=e.ai_analysis.category,
            necessity=e.ai_analysis.necessity,
            health_warning=e.ai_analysis.health_warning,
            recommendation=e.ai_analysis.recommendation,
            created_at=e.ai_analysis.created_at
        )

    return schemas.ExpenseResponse(
        id=e.id,
        user_id=e.user_id,
        category_id=e.category_id,
        category_name=e.category.name if e.category else None,
        product_name=e.product_name,
        amount=e.amount,
        description=e.description,
        expense_date=e.expense_date,
        created_at=e.created_at,
        ai_analysis=ai_resp
    )


@app.get(
    "/expenses/",
    response_model=list[schemas.ExpenseResponse],
    tags=["Expenses"]
)
@app.get(
    "/expenses",
    response_model=list[schemas.ExpenseResponse],
    include_in_schema=False
)
@app.get(
    "/api/expenses",
    response_model=list[schemas.ExpenseResponse],
    include_in_schema=False
)
def list_expenses(
    search: str | None = Query(None, description="Qidiruv matni (izoh yoki kategoriya bo'yicha)"),
    category_id: int | None = Query(None, description="Kategoriya ID bo'yicha filtr"),
    start_date: date | None = Query(None, description="Boshlanish sanasi (YYYY-MM-DD)"),
    end_date: date | None = Query(None, description="Tugash sanasi (YYYY-MM-DD)"),
    min_amount: float | None = Query(None, description="Minimal summa"),
    max_amount: float | None = Query(None, description="Maksimal summa"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Foydalanuvchining barcha xarajatlarini ko'rish (filtr va qidiruv bilan)."""
    items = crud.get_expenses(
        db=db,
        user_id=current_user.id,
        search=search,
        category_id=category_id,
        start_date=start_date,
        end_date=end_date,
        min_amount=min_amount,
        max_amount=max_amount,
        skip=skip,
        limit=limit
    )
    return [_format_expense_response(e) for e in items]


@app.post(
    "/expenses/",
    response_model=schemas.ExpenseResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Expenses"]
)
@app.post(
    "/expenses",
    response_model=schemas.ExpenseResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False
)
@app.post(
    "/api/expenses",
    response_model=schemas.ExpenseResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False
)
def add_expense(
    expense_in: schemas.ExpenseCreate,
    auto_analyze: bool = Query(True, description="Avtomatik AI tahlilini amalga oshirish"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Yangi xarajat qo'shish (ixtiyoriy avtomatik AI tahlili bilan)."""
    cat = crud.get_category_by_id(db, expense_in.category_id)
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kategoriya topilmadi")
    if getattr(cat, "type", None) != "expense":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tanlangan kategoriya xarajat kategoriyasi emas")

    e = crud.create_expense(db, user_id=current_user.id, expense_in=expense_in)

    if auto_analyze:
        try:
            ai_service.analyze_expense(db, expense_id=e.id, user_id=current_user.id)
            db.refresh(e)
        except Exception as exc:
            # Xarajat saqlangan; AI xatosi xarajatni bekor qilmaydi.
            print(f"Auto AI analysis failed for expense {e.id}: {exc}")

    return _format_expense_response(e)


@app.get(
    "/expenses/{id}",
    response_model=schemas.ExpenseResponse,
    tags=["Expenses"]
)
@app.get(
    "/api/expenses/{id}",
    response_model=schemas.ExpenseResponse,
    include_in_schema=False
)
def get_one_expense(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Bitta xarajat ma'lumotlarini olish."""
    e = crud.get_expense(db, user_id=current_user.id, expense_id=id)
    if not e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Xarajat topilmadi")
    return _format_expense_response(e)


@app.patch(
    "/expenses/{id}",
    response_model=schemas.ExpenseResponse,
    tags=["Expenses"]
)
@app.patch(
    "/api/expenses/{id}",
    response_model=schemas.ExpenseResponse,
    include_in_schema=False
)
def patch_one_expense(
    id: int,
    patch_in: schemas.ExpensePatch,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Xarajatni qisman tahrirlash (PATCH /expenses/{id})."""
    if patch_in.category_id is not None:
        cat = crud.get_category_by_id(db, patch_in.category_id)
        if not cat:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kategoriya topilmadi")
        if getattr(cat, "type", None) != "expense":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tanlangan kategoriya xarajat kategoriyasi emas")

    updated = crud.patch_expense(db, user_id=current_user.id, expense_id=id, patch_in=patch_in)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Xarajat topilmadi")
    return _format_expense_response(updated)


@app.put(
    "/expenses/{id}",
    response_model=schemas.ExpenseResponse,
    tags=["Expenses"]
)
@app.put(
    "/api/expenses/{id}",
    response_model=schemas.ExpenseResponse,
    include_in_schema=False
)
def update_one_expense(
    id: int,
    expense_in: schemas.ExpenseUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Xarajatni to'liq yangilash (PUT /expenses/{id})."""
    if expense_in.category_id is not None:
        cat = crud.get_category_by_id(db, expense_in.category_id)
        if not cat:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kategoriya topilmadi")
        if getattr(cat, "type", None) != "expense":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tanlangan kategoriya xarajat kategoriyasi emas")

    updated = crud.update_expense(db, user_id=current_user.id, expense_id=id, expense_in=expense_in)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Xarajat topilmadi")
    return _format_expense_response(updated)


@app.delete(
    "/expenses/{id}",
    tags=["Expenses"]
)
@app.delete(
    "/api/expenses/{id}",
    include_in_schema=False
)
def remove_expense(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Xarajatni o'chirish (DELETE /expenses/{id})."""
    success = crud.delete_expense(db, user_id=current_user.id, expense_id=id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Xarajat topilmadi")
    return {"message": "Xarajat muvaffaqiyatli o'chirildi", "id": id}


# =====================================================================
# 5. HISOBOTLAR VA STATISTIKA (GET /reports/monthly, daily, weekly, total)
# =====================================================================

@app.get(
    "/reports/monthly",
    response_model=schemas.MonthlyReportResponse,
    tags=["Reports"]
)
@app.get(
    "/api/reports/monthly",
    response_model=schemas.MonthlyReportResponse,
    include_in_schema=False
)
def get_monthly_report(
    month: str | None = Query(None, description="Format: 'YYYY-MM', sukut bo'yicha joriy oy"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Oylik hisobot (GET /reports/monthly talabi)."""
    return crud.get_monthly_report(db, user_id=current_user.id, month=month)


@app.get(
    "/reports/daily",
    response_model=schemas.PeriodStatResponse,
    tags=["Reports"]
)
@app.get(
    "/api/reports/daily",
    response_model=schemas.PeriodStatResponse,
    include_in_schema=False
)
def get_daily_report(
    target_date: date | None = Query(None, description="Sana (sukut bo'yicha bugun)"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Kunlik hisobot."""
    return crud.get_period_statistics(db, user_id=current_user.id, period_type="daily", target_date=target_date)


@app.get(
    "/reports/weekly",
    response_model=schemas.PeriodStatResponse,
    tags=["Reports"]
)
@app.get(
    "/api/reports/weekly",
    response_model=schemas.PeriodStatResponse,
    include_in_schema=False
)
def get_weekly_report(
    target_date: date | None = Query(None, description="Hafta ichidagi sana"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Haftalik hisobot."""
    return crud.get_period_statistics(db, user_id=current_user.id, period_type="weekly", target_date=target_date)


@app.get(
    "/reports/total",
    response_model=schemas.TotalExpenseResponse,
    tags=["Reports"]
)
@app.get(
    "/api/reports/total",
    response_model=schemas.TotalExpenseResponse,
    include_in_schema=False
)
def get_total_report(
    start_date: date | None = Query(None, description="Boshlanish sanasi"),
    end_date: date | None = Query(None, description="Tugash sanasi"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Umumiy xarajat summasi va sonini hisoblash."""
    total, count = crud.get_total_expenses(db, user_id=current_user.id, start_date=start_date, end_date=end_date)
    return schemas.TotalExpenseResponse(
        total_expense=total,
        count=count,
        start_date=start_date,
        end_date=end_date
    )


@app.get(
    "/dashboard",
    response_model=schemas.DashboardResponse,
    tags=["Reports"]
)
@app.get(
    "/api/dashboard",
    response_model=schemas.DashboardResponse,
    include_in_schema=False
)
def get_dashboard(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Bosh sahifa: Balans, bugungi xarajat, oylik sarf, budjet holati va diagrammalar."""
    return crud.get_dashboard(db, user_id=current_user.id)


# =====================================================================
# 6. AI TAHLIL MODULI (POST /ai/analyze/{id}, POST /ai/analyze, /ai/ask)
# =====================================================================

@app.post(
    "/ai/analyze/{id}",
    response_model=schemas.AIAnalysisResponse,
    tags=["AI Module"]
)
@app.post(
    "/api/ai/analyze/{id}",
    response_model=schemas.AIAnalysisResponse,
    include_in_schema=False
)
def ai_analyze_expense(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Yakka xarajatni AI orqali tahlil qilish (POST /ai/analyze/{id} talabi):
    - Mahsulot nomi va narxini tekshirish
    - Kategoriya va zarurlik darajasini aniqlash (Zarur, O'rtacha, Isrof)
    - Sog'liq va xavfsizlik ogohlantirishlarini chiqarish
    - Shaxsiy tejash tavsiyasini berish
    """
    try:
        return ai_service.analyze_expense(db, expense_id=id, user_id=current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@app.get(
    "/ai/analyze/{id}",
    response_model=schemas.AIAnalysisResponse,
    tags=["AI Module"]
)
@app.get(
    "/api/ai/analyze/{id}",
    response_model=schemas.AIAnalysisResponse,
    include_in_schema=False
)
def get_saved_ai_analysis(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Xarajat uchun avval bajarilgan AI tahlilini olish."""
    expense = crud.get_expense(db, user_id=current_user.id, expense_id=id)
    if not expense:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Xarajat topilmadi")
    analysis = crud.get_ai_analysis_by_expense_id(db, expense_id=id)
    if not analysis or analysis.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ushbu xarajat uchun AI tahlili hali mavjud emas")
    return analysis


@app.post(
    "/ai/analyze",
    response_model=schemas.AIAnalyzeResponse,
    tags=["AI Module"]
)
@app.post(
    "/api/ai/analyze",
    response_model=schemas.AIAnalyzeResponse,
    include_in_schema=False
)
def ai_analyze_monthly(
    request: schemas.AIAnalyzeRequest | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Foydalanuvchining oylik moliyaviy balansi va xarajatlari bo'yicha umumiy AI tahlili."""
    req_month = request.month if request else None
    return ai_service.analyze_user_finances(db, user_id=current_user.id, month=req_month)


@app.post(
    "/ai/ask",
    response_model=schemas.AIAskResponse,
    tags=["AI Module"]
)
@app.post(
    "/api/ai/ask",
    response_model=schemas.AIAskResponse,
    include_in_schema=False
)
def ai_ask(
    request: schemas.AIAskRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """AI moliyaviy maslahatchiga savol berish (xarajatlar kontekstida)."""
    return ai_service.answer_financial_question(
        db,
        user_id=current_user.id,
        question=request.question
    )


# =====================================================================
# 7. DAROMADLAR VA BUDJETLAR (INCOMES & BUDGETS)
# =====================================================================

@app.get("/incomes/", response_model=list[schemas.IncomeResponse], tags=["Incomes"])
@app.get("/incomes", response_model=list[schemas.IncomeResponse], include_in_schema=False)
@app.get("/api/incomes", response_model=list[schemas.IncomeResponse], include_in_schema=False)
def list_incomes(
    search: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return crud.get_incomes(db, user_id=current_user.id, search=search, start_date=start_date, end_date=end_date, skip=skip, limit=limit)


@app.post("/incomes/", response_model=schemas.IncomeResponse, status_code=status.HTTP_201_CREATED, tags=["Incomes"])
@app.post("/incomes", response_model=schemas.IncomeResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
@app.post("/api/incomes", response_model=schemas.IncomeResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
def add_income(
    income_in: schemas.IncomeCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    cat = crud.get_category_by_id(db, income_in.category_id)
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kategoriya topilmadi")
    if getattr(cat, "type", None) != "income":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tanlangan kategoriya daromad kategoriyasi emas")
    return crud.create_income(db, user_id=current_user.id, income_in=income_in)


@app.delete("/incomes/{id}", tags=["Incomes"])
@app.delete("/api/incomes/{id}", include_in_schema=False)
def remove_income(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    success = crud.delete_income(db, user_id=current_user.id, income_id=id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Daromad topilmadi")
    return {"message": "Daromad muvaffaqiyatli o'chirildi", "id": id}


@app.get("/budgets/", response_model=list[schemas.BudgetResponse], tags=["Budgets"])
@app.get("/budgets", response_model=list[schemas.BudgetResponse], include_in_schema=False)
@app.get("/api/budgets", response_model=list[schemas.BudgetResponse], include_in_schema=False)
def list_budgets(
    month: str | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    target_month = month or date.today().strftime("%Y-%m")
    if not re.fullmatch(r"\d{4}-\d{2}", target_month) or not (1 <= int(target_month[5:7]) <= 12):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="month formati YYYY-MM bo'lishi kerak")
    return crud.get_budgets_with_status(db, user_id=current_user.id, month=target_month)


@app.post("/budgets/", response_model=schemas.BudgetResponse, status_code=status.HTTP_201_CREATED, tags=["Budgets"])
@app.post("/budgets", response_model=schemas.BudgetResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
@app.post("/api/budgets", response_model=schemas.BudgetResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
def set_budget(
    budget_in: schemas.BudgetCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    cat = crud.get_category_by_id(db, budget_in.category_id)
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kategoriya topilmadi")
    if getattr(cat, "type", None) != "expense":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Budjet faqat xarajat kategoriyasiga belgilanadi")

    b = crud.create_or_update_budget(db, user_id=current_user.id, budget_in=budget_in)
    budgets = crud.get_budgets_with_status(db, user_id=current_user.id, month=b.month)
    return next(item for item in budgets if item.id == b.id)


@app.delete("/budgets/{id}", tags=["Budgets"])
@app.delete("/api/budgets/{id}", include_in_schema=False)
def remove_budget(
    id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    success = crud.delete_budget(db, user_id=current_user.id, budget_id=id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budjet topilmadi")
    return {"message": "Budjet muvaffaqiyatli o'chirildi", "id": id}
