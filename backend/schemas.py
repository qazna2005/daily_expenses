from datetime import date, datetime
from pydantic import BaseModel, EmailStr, Field


# =====================================================================
# 1. AUTENTIFIKATSIYA VA FOYDALANUVCHILAR
# =====================================================================

class UserRegister(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=6, max_length=100)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    name: str
    email: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    telegram_id: str | None = None
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class UserProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    password: str | None = Field(default=None, min_length=6, max_length=100)


# =====================================================================
# 2. TELEGRAM VA PROFIL BOG'LASH
# =====================================================================

class TelegramLoginRequest(BaseModel):
    telegram_id: int
    link_code: str | None = None


class TelegramLinkRequest(BaseModel):
    link_code: str = Field(
        min_length=4,
        max_length=32,
        description="Telegram botdan olingan ulanish kodi"
    )


class TelegramLinkResponse(BaseModel):
    success: bool
    message: str
    telegram_id: int | None = None
    telegram_username: str | None = None


class TelegramCodeResponse(BaseModel):
    link_code: str
    instructions: str


class TelegramUserResponse(BaseModel):
    id: int
    telegram_id: int
    user_id: int | None = None
    username: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    link_code: str | None = None
    is_linked: bool = False
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


# =====================================================================
# 3. KATEGORIYALAR
# =====================================================================

class CategoryResponse(BaseModel):
    id: int
    name: str
    type: str

    model_config = {"from_attributes": True}


# =====================================================================
# 4. AI TAHLIL NATIJALARI (AI_ANALYSES)
# =====================================================================

class AIAnalysisResponse(BaseModel):
    id: int
    expense_id: int
    user_id: int
    product_name: str
    price: float
    category: str

    classification: int | None = Field(
        default=None,
        ge=0,
        le=2,
        description="0=Ixtiyoriy, 1=O'rtacha zarur, 2=Zarur"
    )

    necessity: str
    health_warning: str | None = None
    recommendation: str | None = None
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


# =====================================================================
# 5. XARAJATLAR (EXPENSES)
# =====================================================================

class ExpenseCreate(BaseModel):
    category_id: int

    product_name: str | None = Field(
        default=None,
        max_length=255,
        description="Xarid qilingan mahsulot nomi"
    )

    amount: float = Field(
        gt=0,
        description="Xarajat miqdori (noldan katta)"
    )

    description: str | None = Field(default=None, max_length=500)
    expense_date: date = Field(default_factory=date.today)


class ExpenseUpdate(BaseModel):
    category_id: int | None = None

    product_name: str | None = Field(
        default=None,
        max_length=255
    )

    amount: float | None = Field(default=None, gt=0)
    description: str | None = None
    expense_date: date | None = None


class ExpensePatch(BaseModel):
    category_id: int | None = None

    product_name: str | None = Field(
        default=None,
        max_length=255
    )

    amount: float | None = Field(default=None, gt=0)
    description: str | None = None
    expense_date: date | None = None


class ExpenseResponse(BaseModel):
    id: int
    user_id: int
    category_id: int
    category_name: str | None = None

    product_name: str | None = None
    amount: float
    description: str | None = None
    expense_date: date
    created_at: datetime | None = None
    ai_analysis: AIAnalysisResponse | None = None

    model_config = {"from_attributes": True}


class TotalExpenseResponse(BaseModel):
    total_expense: float
    count: int
    period: str | None = None
    start_date: date | None = None
    end_date: date | None = None


# =====================================================================
# 6. DAROMADLAR (INCOMES)
# =====================================================================

class IncomeCreate(BaseModel):
    amount: float = Field(
        gt=0,
        description="Daromad miqdori"
    )

    source: str = Field(
        min_length=1,
        max_length=100,
        description="Daromad manbasi: Oylik, Bonus, etc."
    )

    description: str | None = Field(default=None, max_length=500)
    income_date: date = Field(default_factory=date.today)


class IncomeUpdate(BaseModel):
    amount: float | None = Field(default=None, gt=0)
    source: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    income_date: date | None = None


class IncomeResponse(BaseModel):
    id: int
    user_id: int
    amount: float
    source: str
    description: str | None = None
    income_date: date
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


# =====================================================================
# 7. BUDJETLAR (BUDGETS)
# =====================================================================

class BudgetCreate(BaseModel):
    category_id: int

    amount: float = Field(
        gt=0,
        description="Belgilangan budjet chegarasi"
    )

    month: str = Field(
        description="Oy formati: 'YYYY-MM', masalan '2026-11'"
    )


class BudgetUpdate(BaseModel):
    amount: float = Field(gt=0)


class BudgetResponse(BaseModel):
    id: int
    user_id: int
    category_id: int
    category_name: str | None = None
    amount: float
    spent_amount: float = 0.0
    remaining_amount: float = 0.0
    percentage: float = 0.0
    warning_status: str = "ok"
    month: str
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


# =====================================================================
# 8. STATISTIKA VA HISOBOTLAR (REPORTS)
# =====================================================================

class CategoryStat(BaseModel):
    category_id: int
    category_name: str
    total_amount: float
    count: int
    percentage: float


class DashboardResponse(BaseModel):
    current_balance: float
    today_expense: float
    month_income: float
    month_expense: float
    month_savings: float
    budget_count: int
    budgets_exceeded: int
    recent_expenses: list[ExpenseResponse] = []
    category_stats: list[CategoryStat] = []


class PeriodStatResponse(BaseModel):
    period: str
    start_date: date
    end_date: date
    total_income: float
    total_expense: float
    net_savings: float
    expense_count: int
    income_count: int
    category_breakdown: list[CategoryStat] = []


class MonthlyReportResponse(BaseModel):
    month: str
    start_date: date
    end_date: date
    total_expense: float
    total_income: float
    net_savings: float
    expense_count: int
    income_count: int
    category_breakdown: list[CategoryStat] = []
    top_spending_category: str | None = None


# =====================================================================
# 9. AI TAHLIL VA SAVOL-JAVOB
# =====================================================================

class AIAnalyzeRequest(BaseModel):
    month: str | None = Field(
        default=None,
        description="'YYYY-MM' formati"
    )


class AICategoryInsight(BaseModel):
    category: str
    spent: float
    percentage: float
    advice: str


class AIAnalyzeResponse(BaseModel):
    month: str
    total_income: float
    total_expense: float
    savings: float
    top_spending_category: str | None = None
    summary_advice: str
    category_insights: list[AICategoryInsight] = []
    saving_tips: list[str] = []


class AIAskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)


class AIAskResponse(BaseModel):
    question: str
    answer: str
    context_used: dict | None = None