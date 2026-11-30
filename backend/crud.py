import secrets
from datetime import date, datetime, timedelta
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

import models
import schemas
from auth import hash_password


# =====================================================================
# 1. KATEGORIYALARNI BOSHLANG'ICH YUKLASH (SEED)
# =====================================================================

DEFAULT_CATEGORIES = [
    # Xarajat toifalari
    ("Oziq-ovqat", "expense"),
    ("Transport", "expense"),
    ("Xaridlar", "expense"),
    ("Ta’lim", "expense"),
    ("Uy-ro‘zg‘or", "expense"),
    ("Sog‘liq", "expense"),
    ("Ko‘ngilochar", "expense"),
    ("Aloqa", "expense"),
    ("Kiyim-kechak", "expense"),
    ("Kommunal", "expense"),
    ("Boshqa", "expense"),
    # Daromad toifalari
    ("Oylik maosh", "income"),
    ("Bonus va mukofot", "income"),
    ("Biznes / Savdo", "income"),
    ("Qo'shimcha daromad", "income"),
]


def seed_categories(db: Session):
    """Standart kategoriyalarni bazaga avtomatik kiritish."""
    existing_count = db.query(models.Category).count()
    if existing_count == 0:
        for name, cat_type in DEFAULT_CATEGORIES:
            db.add(models.Category(name=name, type=cat_type))
        db.commit()


def get_categories(db: Session, cat_type: str | None = None) -> list[models.Category]:
    query = db.query(models.Category)
    if cat_type:
        query = query.filter(models.Category.type == cat_type)
    return query.order_by(models.Category.id).all()


def get_category_by_id(db: Session, category_id: int) -> models.Category | None:
    return db.query(models.Category).filter(models.Category.id == category_id).first()


def get_category_by_name(db: Session, name: str) -> models.Category | None:
    return db.query(models.Category).filter(models.Category.name.ilike(name.strip())).first()


# =====================================================================
# 2. FOYDALANUVCHILAR (USERS & AUTH)
# =====================================================================

def get_user_by_email(db: Session, email: str) -> models.User | None:
    return db.query(models.User).filter(models.User.email == email.lower().strip()).first()


def get_user_by_id(db: Session, user_id: int) -> models.User | None:
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_user_by_telegram_id(db: Session, telegram_id: int | str) -> models.User | None:
    # 1. telegram_users orqali qidirish
    tg_u = db.query(models.TelegramUser).filter(
        models.TelegramUser.telegram_id == int(telegram_id),
        models.TelegramUser.is_linked == True,
        models.TelegramUser.user_id != None
    ).first()
    if tg_u and tg_u.user:
        return tg_u.user

    # 2. users jadvalidagi telegram_id maydoni orqali tekshirish
    return db.query(models.User).filter(models.User.telegram_id == str(telegram_id)).first()


def create_user(db: Session, user_in: schemas.UserRegister) -> models.User:
    db_user = models.User(
        name=user_in.name.strip(),
        email=user_in.email.lower().strip(),
        password_hash=hash_password(user_in.password)
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def update_user_profile(
    db: Session,
    user: models.User,
    profile_in: schemas.UserProfileUpdate
) -> models.User:
    if profile_in.name:
        user.name = profile_in.name.strip()
    if profile_in.password:
        user.password_hash = hash_password(profile_in.password)
    db.commit()
    db.refresh(user)
    return user


# =====================================================================
# 3. TELEGRAM USERLAR VA MOBIL ILOVA BILAN BOG'LASH
# =====================================================================

def get_or_create_telegram_user(
    db: Session,
    telegram_id: int,
    username: str | None = None,
    first_name: str | None = None,
    last_name: str | None = None
) -> models.TelegramUser:
    tg_u = db.query(models.TelegramUser).filter(models.TelegramUser.telegram_id == telegram_id).first()
    if not tg_u:
        tg_u = models.TelegramUser(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            is_linked=False
        )
        db.add(tg_u)
        db.commit()
        db.refresh(tg_u)
    else:
        # Ma'lumotlarni yangilash
        changed = False
        if username is not None and tg_u.username != username:
            tg_u.username = username
            changed = True
        if first_name is not None and tg_u.first_name != first_name:
            tg_u.first_name = first_name
            changed = True
        if last_name is not None and tg_u.last_name != last_name:
            tg_u.last_name = last_name
            changed = True
        if changed:
            db.commit()
            db.refresh(tg_u)
    return tg_u


def generate_telegram_link_code(db: Session, telegram_id: int) -> str:
    """Telegram bot foydalanuvchisi uchun bir martalik 6 xonali ulanish kodini generatsiya qilish."""
    tg_u = get_or_create_telegram_user(db, telegram_id)
    # 6 xonali tasodifiy raqam (masalan, 748291)
    code = f"{secrets.randbelow(900000) + 100000}"
    tg_u.link_code = code
    db.commit()
    db.refresh(tg_u)
    return code


def link_telegram_by_code(db: Session, user_id: int, link_code: str) -> tuple[bool, str, models.TelegramUser | None]:
    """Mobil ilovada kiritilgan kod orqali Telegram akkauntini bog'lash."""
    clean_code = link_code.strip()
    tg_u = db.query(models.TelegramUser).filter(models.TelegramUser.link_code == clean_code).first()
    if not tg_u:
        return False, "Ulanish kodi noto'g'ri yoki muddati o'tgan", None

    user = get_user_by_id(db, user_id)
    if not user:
        return False, "Foydalanuvchi topilmadi", None

    tg_u.user_id = user.id
    tg_u.is_linked = True
    tg_u.link_code = None  # Kod bir martalik, ishlatilgach o'chiriladi
    user.telegram_id = str(tg_u.telegram_id)

    db.commit()
    db.refresh(tg_u)
    db.refresh(user)
    return True, "Telegram akkaunt mobil ilova bilan muvaffaqiyatli bog'landi!", tg_u


def link_telegram_direct(db: Session, user_id: int, telegram_id: int) -> tuple[bool, str]:
    """Telegram botda /login qilinganda to'g'ridan-to'g'ri bog'lash."""
    user = get_user_by_id(db, user_id)
    if not user:
        return False, "Foydalanuvchi topilmadi"

    tg_u = get_or_create_telegram_user(db, telegram_id)
    tg_u.user_id = user.id
    tg_u.is_linked = True
    tg_u.link_code = None
    user.telegram_id = str(telegram_id)

    db.commit()
    return True, "Akkauntingiz Telegram boti bilan muvaffaqiyatli bog'landi!"


def unlink_telegram(db: Session, user_id: int) -> bool:
    """Foydalanuvchi akkauntini Telegramdan uzish."""
    user = get_user_by_id(db, user_id)
    if not user:
        return False

    db.query(models.TelegramUser).filter(models.TelegramUser.user_id == user_id).update({
        models.TelegramUser.is_linked: False,
        models.TelegramUser.user_id: None,
        models.TelegramUser.link_code: None
    })
    user.telegram_id = None
    db.commit()
    return True


# =====================================================================
# 4. XARAJATLAR (EXPENSES CRUD)
# =====================================================================

def create_expense(
    db: Session,
    user_id: int,
    expense_in: schemas.ExpenseCreate
) -> models.Expense:
    db_expense = models.Expense(
        user_id=user_id,
        category_id=expense_in.category_id,
        product_name=expense_in.product_name.strip() if expense_in.product_name else None,
        amount=expense_in.amount,
        description=expense_in.description.strip() if expense_in.description else None,
        expense_date=expense_in.expense_date
    )
    db.add(db_expense)
    db.commit()
    db.refresh(db_expense)
    return db_expense


def get_expenses(
    db: Session,
    user_id: int,
    search: str | None = None,
    category_id: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    min_amount: float | None = None,
    max_amount: float | None = None,
    skip: int = 0,
    limit: int = 100
) -> list[models.Expense]:
    query = db.query(models.Expense).filter(models.Expense.user_id == user_id)

    if category_id:
        query = query.filter(models.Expense.category_id == category_id)
    if start_date:
        query = query.filter(models.Expense.expense_date >= start_date)
    if end_date:
        query = query.filter(models.Expense.expense_date <= end_date)
    if min_amount is not None:
        query = query.filter(models.Expense.amount >= min_amount)
    if max_amount is not None:
        query = query.filter(models.Expense.amount <= max_amount)
    if search:
        query = query.filter(
            or_(
                models.Expense.description.ilike(f"%{search}%"),
                models.Expense.product_name.ilike(f"%{search}%"),
                models.Expense.category.has(models.Category.name.ilike(f"%{search}%"))
            )
        )

    return query.order_by(models.Expense.expense_date.desc(), models.Expense.id.desc()).offset(skip).limit(limit).all()


def get_expense(db: Session, user_id: int, expense_id: int) -> models.Expense | None:
    return db.query(models.Expense).filter(
        models.Expense.id == expense_id,
        models.Expense.user_id == user_id
    ).first()


def update_expense(
    db: Session,
    user_id: int,
    expense_id: int,
    expense_in: schemas.ExpenseUpdate
) -> models.Expense | None:
    db_expense = get_expense(db, user_id, expense_id)
    if not db_expense:
        return None

    update_data = expense_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field == "description" and value:
            value = value.strip()
        setattr(db_expense, field, value)

    db.commit()
    db.refresh(db_expense)
    return db_expense


def patch_expense(
    db: Session,
    user_id: int,
    expense_id: int,
    patch_in: schemas.ExpensePatch
) -> models.Expense | None:
    """PATCH metodini qo'llab-quvvatlash (qisman tahrirlash)."""
    db_expense = get_expense(db, user_id, expense_id)
    if not db_expense:
        return None

    update_data = patch_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            if field == "description" and isinstance(value, str):
                value = value.strip()
            setattr(db_expense, field, value)

    db.commit()
    db.refresh(db_expense)
    return db_expense


def delete_expense(db: Session, user_id: int, expense_id: int) -> bool:
    db_expense = get_expense(db, user_id, expense_id)
    if not db_expense:
        return False
    db.delete(db_expense)
    db.commit()
    return True


def get_total_expenses(
    db: Session,
    user_id: int,
    start_date: date | None = None,
    end_date: date | None = None
) -> tuple[float, int]:
    """Foydalanuvchining umumiy xarajat summasi va sonini hisoblash."""
    query = db.query(
        func.coalesce(func.sum(models.Expense.amount), 0.0),
        func.count(models.Expense.id)
    ).filter(models.Expense.user_id == user_id)

    if start_date:
        query = query.filter(models.Expense.expense_date >= start_date)
    if end_date:
        query = query.filter(models.Expense.expense_date <= end_date)

    sum_amt, count = query.first()
    return float(sum_amt), int(count)


# =====================================================================
# 5. AI TAHLIL NATIJALARI (AI_ANALYSES)
# =====================================================================

def create_or_update_ai_analysis(
    db: Session,
    expense_id: int,
    user_id: int,
    product_name: str,
    price: float,
    category: str,
    necessity: str,
    classification: int | None = None,
    health_warning: str | None = None,
    recommendation: str | None = None
) -> models.AIAnalysis:
    existing = db.query(models.AIAnalysis).filter(models.AIAnalysis.expense_id == expense_id).first()
    if existing:
        existing.product_name = product_name
        existing.price = price
        existing.category = category
        existing.necessity = necessity
        existing.classification = classification
        existing.health_warning = health_warning
        existing.recommendation = recommendation
        db.commit()
        db.refresh(existing)
        return existing

    ai_obj = models.AIAnalysis(
        expense_id=expense_id,
        user_id=user_id,
        product_name=product_name,
        price=price,
        category=category,
        necessity=necessity,
        classification=classification,
        health_warning=health_warning,
        recommendation=recommendation
    )
    db.add(ai_obj)
    db.commit()
    db.refresh(ai_obj)
    return ai_obj


def get_ai_analysis_by_expense_id(db: Session, expense_id: int) -> models.AIAnalysis | None:
    return db.query(models.AIAnalysis).filter(models.AIAnalysis.expense_id == expense_id).first()


# =====================================================================
# 6. DAROMADLAR (INCOMES CRUD)
# =====================================================================

def create_income(
    db: Session,
    user_id: int,
    income_in: schemas.IncomeCreate
) -> models.Income:
    db_income = models.Income(
        user_id=user_id,
        amount=income_in.amount,
        source=income_in.source.strip(),
        description=income_in.description.strip() if income_in.description else None,
        income_date=income_in.income_date
    )
    db.add(db_income)
    db.commit()
    db.refresh(db_income)
    return db_income


def get_incomes(
    db: Session,
    user_id: int,
    search: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    skip: int = 0,
    limit: int = 100
) -> list[models.Income]:
    query = db.query(models.Income).filter(models.Income.user_id == user_id)

    if start_date:
        query = query.filter(models.Income.income_date >= start_date)
    if end_date:
        query = query.filter(models.Income.income_date <= end_date)
    if search:
        query = query.filter(
            or_(
                models.Income.source.ilike(f"%{search}%"),
                models.Income.description.ilike(f"%{search}%")
            )
        )

    return query.order_by(models.Income.income_date.desc(), models.Income.id.desc()).offset(skip).limit(limit).all()


def get_income(db: Session, user_id: int, income_id: int) -> models.Income | None:
    return db.query(models.Income).filter(
        models.Income.id == income_id,
        models.Income.user_id == user_id
    ).first()


def update_income(
    db: Session,
    user_id: int,
    income_id: int,
    income_in: schemas.IncomeUpdate
) -> models.Income | None:
    db_income = get_income(db, user_id, income_id)
    if not db_income:
        return None

    update_data = income_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_income, field, value)

    db.commit()
    db.refresh(db_income)
    return db_income


def delete_income(db: Session, user_id: int, income_id: int) -> bool:
    db_income = get_income(db, user_id, income_id)
    if not db_income:
        return False
    db.delete(db_income)
    db.commit()
    return True


# =====================================================================
# 7. BUDJETLAR (BUDGETS CRUD)
# =====================================================================

def create_or_update_budget(
    db: Session,
    user_id: int,
    budget_in: schemas.BudgetCreate
) -> models.Budget:
    existing = db.query(models.Budget).filter(
        models.Budget.user_id == user_id,
        models.Budget.category_id == budget_in.category_id,
        models.Budget.month == budget_in.month
    ).first()

    if existing:
        existing.amount = budget_in.amount
        db.commit()
        db.refresh(existing)
        return existing

    db_budget = models.Budget(
        user_id=user_id,
        category_id=budget_in.category_id,
        amount=budget_in.amount,
        month=budget_in.month
    )
    db.add(db_budget)
    db.commit()
    db.refresh(db_budget)
    return db_budget


def get_budgets_with_status(
    db: Session,
    user_id: int,
    month: str
) -> list[schemas.BudgetResponse]:
    budgets = db.query(models.Budget).filter(
        models.Budget.user_id == user_id,
        models.Budget.month == month
    ).all()

    year, m = map(int, month.split("-"))
    start_d = date(year, m, 1)
    if m == 12:
        end_d = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_d = date(year, m + 1, 1) - timedelta(days=1)

    result = []
    for b in budgets:
        spent = db.query(func.coalesce(func.sum(models.Expense.amount), 0.0)).filter(
            models.Expense.user_id == user_id,
            models.Expense.category_id == b.category_id,
            models.Expense.expense_date >= start_d,
            models.Expense.expense_date <= end_d
        ).scalar() or 0.0

        remaining = b.amount - spent
        pct = round((spent / b.amount * 100), 2) if b.amount > 0 else 0.0

        if pct >= 100.0:
            status = "exceeded"
        elif pct >= 80.0:
            status = "warning"
        else:
            status = "ok"

        result.append(schemas.BudgetResponse(
            id=b.id,
            user_id=b.user_id,
            category_id=b.category_id,
            category_name=b.category.name if b.category else None,
            amount=b.amount,
            spent_amount=float(spent),
            remaining_amount=float(remaining),
            percentage=pct,
            warning_status=status,
            month=b.month,
            created_at=b.created_at
        ))

    return result


def update_budget(
    db: Session,
    user_id: int,
    budget_id: int,
    amount: float
) -> models.Budget | None:
    db_budget = db.query(models.Budget).filter(
        models.Budget.id == budget_id,
        models.Budget.user_id == user_id
    ).first()
    if not db_budget:
        return None
    db_budget.amount = amount
    db.commit()
    db.refresh(db_budget)
    return db_budget


def delete_budget(db: Session, user_id: int, budget_id: int) -> bool:
    db_budget = db.query(models.Budget).filter(
        models.Budget.id == budget_id,
        models.Budget.user_id == user_id
    ).first()
    if not db_budget:
        return False
    db.delete(db_budget)
    db.commit()
    return True


# =====================================================================
# 8. STATISTIKA VA HISOBOTLAR (REPORTS)
# =====================================================================

def get_category_statistics(
    db: Session,
    user_id: int,
    start_date: date,
    end_date: date
) -> list[schemas.CategoryStat]:
    rows = (
        db.query(
            models.Expense.category_id,
            models.Category.name,
            func.coalesce(func.sum(models.Expense.amount), 0.0).label("total"),
            func.count(models.Expense.id).label("count")
        )
        .join(models.Category, models.Expense.category_id == models.Category.id)
        .filter(
            models.Expense.user_id == user_id,
            models.Expense.expense_date >= start_date,
            models.Expense.expense_date <= end_date
        )
        .group_by(models.Expense.category_id, models.Category.name)
        .order_by(func.sum(models.Expense.amount).desc())
        .all()
    )

    total_sum = sum(float(r.total) for r in rows)
    stats = []
    for r in rows:
        amount = float(r.total)
        pct = round((amount / total_sum * 100), 2) if total_sum > 0 else 0.0
        stats.append(schemas.CategoryStat(
            category_id=r.category_id,
            category_name=r.name,
            total_amount=amount,
            count=int(r.count),
            percentage=pct
        ))
    return stats


def get_period_statistics(
    db: Session,
    user_id: int,
    period_type: str,
    target_date: date | None = None
) -> schemas.PeriodStatResponse:
    today = target_date or date.today()

    if period_type == "daily":
        start_d = today
        end_d = today
    elif period_type == "weekly":
        start_d = today - timedelta(days=today.weekday())  # Dushanba
        end_d = today
    elif period_type == "monthly":
        start_d = today.replace(day=1)
        end_d = today
    else:
        start_d = date(2000, 1, 1)
        end_d = today

    inc_sum, inc_count = db.query(
        func.coalesce(func.sum(models.Income.amount), 0.0),
        func.count(models.Income.id)
    ).filter(
        models.Income.user_id == user_id,
        models.Income.income_date >= start_d,
        models.Income.income_date <= end_d
    ).first()

    exp_sum, exp_count = db.query(
        func.coalesce(func.sum(models.Expense.amount), 0.0),
        func.count(models.Expense.id)
    ).filter(
        models.Expense.user_id == user_id,
        models.Expense.expense_date >= start_d,
        models.Expense.expense_date <= end_d
    ).first()

    categories = get_category_statistics(db, user_id, start_d, end_d)

    return schemas.PeriodStatResponse(
        period=period_type,
        start_date=start_d,
        end_date=end_d,
        total_income=float(inc_sum),
        total_expense=float(exp_sum),
        net_savings=float(inc_sum - exp_sum),
        income_count=int(inc_count),
        expense_count=int(exp_count),
        category_breakdown=categories
    )


def get_monthly_report(
    db: Session,
    user_id: int,
    month: str | None = None
) -> schemas.MonthlyReportResponse:
    """Oylik to'liq hisobot (GET /reports/monthly talabi uchun)."""
    target_month = month or date.today().strftime("%Y-%m")
    year, m = map(int, target_month.split("-"))
    start_d = date(year, m, 1)
    if m == 12:
        end_d = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_d = date(year, m + 1, 1) - timedelta(days=1)

    exp_sum, exp_count = db.query(
        func.coalesce(func.sum(models.Expense.amount), 0.0),
        func.count(models.Expense.id)
    ).filter(
        models.Expense.user_id == user_id,
        models.Expense.expense_date >= start_d,
        models.Expense.expense_date <= end_d
    ).first()

    inc_sum, inc_count = db.query(
        func.coalesce(func.sum(models.Income.amount), 0.0),
        func.count(models.Income.id)
    ).filter(
        models.Income.user_id == user_id,
        models.Income.income_date >= start_d,
        models.Income.income_date <= end_d
    ).first()

    categories = get_category_statistics(db, user_id, start_d, end_d)
    top_cat = categories[0].category_name if categories else None

    return schemas.MonthlyReportResponse(
        month=target_month,
        start_date=start_d,
        end_date=end_d,
        total_expense=float(exp_sum),
        total_income=float(inc_sum),
        net_savings=float(inc_sum - exp_sum),
        expense_count=int(exp_count),
        income_count=int(inc_count),
        category_breakdown=categories,
        top_spending_category=top_cat
    )


def get_dashboard(db: Session, user_id: int) -> schemas.DashboardResponse:
    today = date.today()
    month_start = today.replace(day=1)
    current_month_str = today.strftime("%Y-%m")

    all_income = db.query(func.coalesce(func.sum(models.Income.amount), 0.0)).filter(
        models.Income.user_id == user_id
    ).scalar() or 0.0

    all_expense = db.query(func.coalesce(func.sum(models.Expense.amount), 0.0)).filter(
        models.Expense.user_id == user_id
    ).scalar() or 0.0

    current_balance = float(all_income - all_expense)

    today_expense = db.query(func.coalesce(func.sum(models.Expense.amount), 0.0)).filter(
        models.Expense.user_id == user_id,
        models.Expense.expense_date == today
    ).scalar() or 0.0

    month_income = db.query(func.coalesce(func.sum(models.Income.amount), 0.0)).filter(
        models.Income.user_id == user_id,
        models.Income.income_date >= month_start
    ).scalar() or 0.0

    month_expense = db.query(func.coalesce(func.sum(models.Expense.amount), 0.0)).filter(
        models.Expense.user_id == user_id,
        models.Expense.expense_date >= month_start
    ).scalar() or 0.0

    budgets = get_budgets_with_status(db, user_id, current_month_str)
    exceeded_count = sum(1 for b in budgets if b.warning_status == "exceeded")

    recent_expenses = db.query(models.Expense).filter(
        models.Expense.user_id == user_id
    ).order_by(models.Expense.expense_date.desc(), models.Expense.id.desc()).limit(5).all()

    cat_stats = get_category_statistics(db, user_id, month_start, today)

    return schemas.DashboardResponse(
        current_balance=current_balance,
        today_expense=float(today_expense),
        month_income=float(month_income),
        month_expense=float(month_expense),
        month_savings=float(month_income - month_expense),
        budget_count=len(budgets),
        budgets_exceeded=exceeded_count,
        recent_expenses=[
            schemas.ExpenseResponse(
                id=e.id,
                user_id=e.user_id,
                category_id=e.category_id,
                category_name=e.category.name if e.category else None,
                product_name=e.product_name,
                amount=e.amount,
                description=e.description,
                expense_date=e.expense_date,
                created_at=e.created_at,
                ai_analysis=schemas.AIAnalysisResponse(
                    id=e.ai_analysis.id,
                    expense_id=e.ai_analysis.expense_id,
                    user_id=e.ai_analysis.user_id,
                    product_name=e.ai_analysis.product_name,
                    price=e.ai_analysis.price,
                    category=e.ai_analysis.category,
                    necessity=e.ai_analysis.necessity,
                    classification=e.ai_analysis.classification,
                    health_warning=e.ai_analysis.health_warning,
                    recommendation=e.ai_analysis.recommendation,
                    created_at=e.ai_analysis.created_at
                ) if e.ai_analysis else None
            ) for e in recent_expenses
        ],
        category_stats=cat_stats
    )


# =====================================================================
# 9. AI TARIXI (AI_REQUESTS)
# =====================================================================

def log_ai_request(db: Session, user_id: int, question: str, response: str):
    log = models.AIRequest(
        user_id=user_id,
        question=question,
        response=response
    )
    db.add(log)
    db.commit()
    return log
