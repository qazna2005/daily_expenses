import os
from datetime import date, timedelta
import httpx
from sqlalchemy import func
from sqlalchemy.orm import Session

import models
import schemas
import crud

# 3-odam yaratgan AI xizmatining URL manzili (.env orqali sozlanadi)
AI_SERVICE_URL = os.getenv("AI_SERVICE_URL", "").strip()


# =====================================================================
# 1. YAKKA XARAJATNI AI ORQALI TAHLIL QILISH (POST /ai/analyze/{id})
# =====================================================================

def analyze_expense(
    db: Session,
    expense_id: int,
    user_id: int
) -> schemas.AIAnalysisResponse:
    """Bitta xarajatni tahlil qiladi, AI natijasini saqlaydi va API uchun qaytaradi."""
    expense = crud.get_expense(db, user_id=user_id, expense_id=expense_id)
    if not expense:
        raise ValueError("Xarajat topilmadi yoki sizga tegishli emas")

    category_name = expense.category.name if expense.category else "Boshqa"
    description = expense.description or ""
    # Yangi modelda product_name alohida maydon; eski yozuvlar uchun fallback.
    product_name = (getattr(expense, "product_name", None) or description.strip() or category_name).strip()
    price = float(expense.amount)

    necessity = "O'rtacha zarur"
    classification = 1  # 0=Ixtiyoriy, 1=O'rtacha zarur, 2=Zarur
    health_warning = None
    recommendation = "Xarajatni o'zingizning budjetingiz va ehtiyojlaringizga qarab baholang."

    external_success = False
    if AI_SERVICE_URL:
        try:
            payload = {
                "expense_id": expense.id,
                "user_id": user_id,
                "product_name": product_name,
                "price": price,
                "category": category_name,
                "description": description,
                "expense_date": str(expense.expense_date)
            }
            with httpx.Client(timeout=4.0) as client:
                res = client.post(f"{AI_SERVICE_URL.rstrip('/')}/analyze", json=payload)
                if res.status_code == 200:
                    data = res.json()
                    product_name = data.get("product_name") or product_name
                    necessity = data.get("necessity") or necessity
                    # Tashqi servis classification yuborsa, faqat 0/1/2 qabul qilamiz.
                    external_classification = data.get("classification")
                    if external_classification in (0, 1, 2):
                        classification = external_classification
                    else:
                        # necessity matni asosida mos raqamli qiymatni aniqlash
                        n_lower = str(necessity).lower()
                        if any(word in n_lower for word in ["ixtiyoriy", "nozarur", "isrof"]):
                            classification = 0
                        elif any(word in n_lower for word in ["zarur", "shart"]):
                            classification = 2
                        else:
                            classification = 1
                    health_warning = data.get("health_warning")
                    recommendation = data.get("recommendation") or recommendation
                    external_success = True
        except Exception:
            # AI xizmati ishlamasa, ichki qoidaviy tahlil bajariladi.
            external_success = False

    if not external_success:
        text_for_analysis = f"{product_name} {description} {category_name}".lower()

        if any(w in text_for_analysis for w in ["tamaki", "sigaret", "nosvoy", "vape", "kalyan", "iqos", "aroq", "pivo", "vino", "alkogol", "konyak", "whiskey"]):
            necessity = "Ixtiyoriy / Salomatlikka zararli"
            classification = 0
            health_warning = "Ushbu mahsulot sog'liq uchun xavf tug'dirishi mumkin. Sog'liq bo'yicha qarorlarni ishonchli mutaxassis bilan muhokama qiling."
            recommendation = "Bu turdagi xarajatni qayta ko'rib chiqish va xavfsizroq tanlovlarni ko'rib chiqish tavsiya etiladi."

        elif any(w in text_for_analysis for w in ["flash", "redbull", "red bull", "monster", "gorilla", "energetik", "sting", "adrenalin"]):
            necessity = "Ixtiyoriy"
            classification = 0
            health_warning = "Energetik ichimliklar kofein miqdori sabab ayrim odamlarga noqulay ta'sir ko'rsatishi mumkin."
            recommendation = "Ichimlik tanlashda tarkibi va kofein miqdoriga e'tibor bering."

        elif any(w in text_for_analysis for w in ["lavash", "burger", "donar", "hot-dog", "hotdog", "pizza", "shourma", "kfc", "cola", "pepsi", "fanta", "chips"]):
            necessity = "Ixtiyoriy"
            classification = 0
            health_warning = None
            recommendation = "Bu xarajatni umumiy budjetingiz va ovqatlanish ehtiyojlaringiz bilan solishtirib ko'ring."

        elif any(w in text_for_analysis for w in ["dori", "apteka", "shifoxona", "vrach", "tahlil", "vitamin", "analiz", "shifo", "klinika"]):
            necessity = "Zarur"
            classification = 2
            health_warning = "Dori vositalarini shifokor tavsiyasi asosida qabul qilish muhim."
            recommendation = "Sog'liq bilan bog'liq xarajatlarni zaruriyatga qarab rejalashtiring."

        elif any(w in text_for_analysis for w in ["kitob", "kurs", "repetitor", "kontrakt", "o'qish", "seminar", "dars", "talim", "ta'lim"]):
            necessity = "Zarur"
            classification = 2
            health_warning = None
            recommendation = "Ta'lim va bilimga oid xarajatlarni rejangizga kiritib boring."

        elif any(w in text_for_analysis for w in ["benzin", "metan", "propan", "zapravka", "taksi", "yandex", "avtobus", "metro"]):
            necessity = "Zarur"
            classification = 2
            health_warning = None
            recommendation = "Transport xarajatlarini oldindan rejalashtirish foydali."

        elif "oziq" in category_name.lower() or "ro'zg'or" in category_name.lower() or "ovqat" in category_name.lower():
            necessity = "Zarur"
            classification = 2
            health_warning = None
            recommendation = "Oziq-ovqat va ro'zg'or xarajatlarini ehtiyojlar ro'yxati asosida rejalashtiring."

        elif "ko'ngilochar" in category_name.lower() or any(w in text_for_analysis for w in ["kino", "klub", "oyin", "konsert"]):
            necessity = "Ixtiyoriy"
            classification = 0
            health_warning = None
            recommendation = "Dam olish xarajatlarini budjetga mos ravishda rejalashtiring."

        else:
            necessity = "O'rtacha zarur"
            classification = 1
            health_warning = None
            recommendation = "Xarajatni budjet va shaxsiy ehtiyojlaringizga mosligini tekshiring."

    analysis_obj = crud.create_or_update_ai_analysis(
        db=db,
        expense_id=expense.id,
        user_id=user_id,
        product_name=product_name,
        price=price,
        category=category_name,
        necessity=necessity,
        classification=classification,
        health_warning=health_warning,
        recommendation=recommendation
    )

    return schemas.AIAnalysisResponse(
        id=analysis_obj.id,
        expense_id=analysis_obj.expense_id,
        user_id=analysis_obj.user_id,
        product_name=analysis_obj.product_name,
        price=analysis_obj.price,
        category=analysis_obj.category,
        necessity=analysis_obj.necessity,
        classification=analysis_obj.classification,
        health_warning=analysis_obj.health_warning,
        recommendation=analysis_obj.recommendation,
        created_at=analysis_obj.created_at
    )


# =====================================================================
# 2. OYLIK MOLIYAVIY TAHLIL (POST /ai/analyze)
# =====================================================================

def analyze_user_finances(
    db: Session,
    user_id: int,
    month: str | None = None
) -> schemas.AIAnalyzeResponse:
    today = date.today()
    target_month = month or today.strftime("%Y-%m")
    year, m = map(int, target_month.split("-"))
    start_d = date(year, m, 1)
    if m == 12:
        end_d = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_d = date(year, m + 1, 1) - timedelta(days=1)

    total_income = db.query(func.coalesce(func.sum(models.Income.amount), 0.0)).filter(
        models.Income.user_id == user_id,
        models.Income.income_date >= start_d,
        models.Income.income_date <= end_d
    ).scalar() or 0.0

    total_expense = db.query(func.coalesce(func.sum(models.Expense.amount), 0.0)).filter(
        models.Expense.user_id == user_id,
        models.Expense.expense_date >= start_d,
        models.Expense.expense_date <= end_d
    ).scalar() or 0.0

    savings = float(total_income - total_expense)

    cat_stats = crud.get_category_statistics(db, user_id, start_d, end_d)
    top_cat = cat_stats[0] if cat_stats else None

    budgets = crud.get_budgets_with_status(db, user_id, target_month)
    exceeded_budgets = [b for b in budgets if b.warning_status == "exceeded"]
    warning_budgets = [b for b in budgets if b.warning_status == "warning"]

    insights: list[schemas.AICategoryInsight] = []
    tips: list[str] = []

    for cat in cat_stats:
        cat_lower = cat.category_name.lower()
        pct = cat.percentage
        amt = cat.total_amount

        advice = ""
        if "oziq" in cat_lower or "ovqat" in cat_lower:
            if pct > 40:
                advice = f"Oziq-ovqat xarajatlaringiz jami xarajatning {pct}% ini tashkil etmoqda (me'yordan yuqori). Kafe/restoranlarni kamaytirish tavsiya etiladi."
                tips.append("Haftalik taomnoma tuzib, faqat ro'yxat bo'yicha bozor qilish orqali oziq-ovqat sarfini 15-20% tejash mumkin.")
            else:
                advice = f"Oziq-ovqat xarajatlari ({pct}%) me'yorida va yaxshi boshqarilmoqda."

        elif "transport" in cat_lower:
            if pct > 20:
                advice = f"Transport xarajatlari ({pct}%) yuqori. Taksi o'rniga jamoat transportidan foydalanishni ko'rib chiqing."
                tips.append("Jamoat transporti oylik yo'l chiptalaridan foydalanib, har oy 100 000+ so'm tejash mumkin.")
            else:
                advice = f"Transport sarf-xarajati ({pct}%) barqaror."

        elif "ko'ngilochar" in cat_lower or "dam" in cat_lower:
            if pct > 15:
                advice = f"Dam olish va ko'ngilochar xarajatlar ({pct}%) oylik jamg'armangizga sezilarli ta'sir qilmoqda."
                tips.append("Keraksiz spontan xaridlarni 48 soatlik kutish qoidasi bilan cheklang.")
            else:
                advice = f"Dam olish xarajatlari ({pct}%) nazorat ostida."
        else:
            advice = f"'{cat.category_name}' xarajatlari {pct}% ulushga ega ({amt:,.0f} so'm)."

        insights.append(schemas.AICategoryInsight(
            category=cat.category_name,
            spent=amt,
            percentage=pct,
            advice=advice
        ))

    summary_parts = []
    if total_expense == 0:
        summary_parts.append(f"{target_month} oyida hali xarajatlar mavjud emas.")
    else:
        if savings > 0:
            summary_parts.append(
                f"Siz bu oyda muvaffaqiyatli {savings:,.0f} so'm tejashga erishdingiz (Daromad: {total_income:,.0f} so'm, Xarajat: {total_expense:,.0f} so'm)."
            )
        elif savings < 0:
            summary_parts.append(
                f"Diqqat! Ushbu oyda xarajatlaringiz daromadingizdan {abs(savings):,.0f} so'mga oshib ketdi."
            )
        else:
            summary_parts.append(f"Xarajatlaringiz jami: {total_expense:,.0f} so'm.")

    if top_cat:
        summary_parts.append(
            f"Eng katta xarajat '{top_cat.category_name}' toifasiga to'g'ri kelmoqda ({top_cat.total_amount:,.0f} so'm, {top_cat.percentage}%)."
        )

    if exceeded_budgets:
        summary_parts.append(
            f"Ogohlantirish: {', '.join(b.category_name for b in exceeded_budgets)} toifasida budjet limiti oshib ketdi!"
        )
    elif warning_budgets:
        summary_parts.append(
            f"Eslatma: {', '.join(b.category_name for b in warning_budgets)} toifasidagi budjetning 80% dan ko'prog'i sarflandi."
        )

    if not tips:
        tips.append("50/30/20 qoidasiga amal qiling: 50% zaruriy ehtiyojlar, 30% xohishlar, 20% jamg'arma.")
        tips.append("Kutilmagan xarajatlar uchun har bir daromadning kamida 10% ini zaxiraga ajrating.")

    summary_text = " ".join(summary_parts)

    response = schemas.AIAnalyzeResponse(
        month=target_month,
        total_income=float(total_income),
        total_expense=float(total_expense),
        savings=float(savings),
        top_spending_category=top_cat.category_name if top_cat else None,
        summary_advice=summary_text,
        category_insights=insights,
        saving_tips=tips[:3]
    )

    crud.log_ai_request(
        db,
        user_id=user_id,
        question=f"{target_month} oylik xarajatlar tahlili",
        response=summary_text
    )

    return response


# =====================================================================
# 3. AI MOLIYAVIY SAVOL-JAVOB (POST /ai/ask)
# =====================================================================

def answer_financial_question(
    db: Session,
    user_id: int,
    question: str
) -> schemas.AIAskResponse:
    dashboard = crud.get_dashboard(db, user_id)
    q_lower = question.lower()

    context = {
        "current_balance": dashboard.current_balance,
        "today_expense": dashboard.today_expense,
        "month_expense": dashboard.month_expense,
        "month_income": dashboard.month_income,
        "month_savings": dashboard.month_savings,
        "top_category": dashboard.category_stats[0].category_name if dashboard.category_stats else "Mavjud emas"
    }

    if "qancha" in q_lower and ("qoldi" in q_lower or "balans" in q_lower or "pulim" in q_lower):
        answer = (
            f"Sizning hozirgi joriy balansingiz: {dashboard.current_balance:,.0f} so'm. "
            f"Bu oyda {dashboard.month_income:,.0f} so'm daromad va {dashboard.month_expense:,.0f} so'm xarajat qildingiz."
        )
    elif "bugun" in q_lower:
        answer = f"Bugungi kundagi umumiy xarajatlaringiz: {dashboard.today_expense:,.0f} so'm."
    elif "tejash" in q_lower or "maslahat" in q_lower:
        top = context["top_category"]
        answer = (
            f"Xarajatlaringizni tahlil qildim. Eng ko'p mablag'ingiz '{top}' toifasiga sarflanmoqda. "
            f"Agar ushbu toifadagi xarajatlarni 10-15% ga optimallashtirsangiz, "
            f"har oy qo'shimcha mablag' tejab, jamg'armangizni ko'paytirishingiz mumkin."
        )
    elif "ko'p" in q_lower or "qayerga" in q_lower:
        answer = (
            f"Siz bu oy eng ko'p mablag'ni '{context['top_category']}' toifasiga sarfladingiz. "
            f"Bu toifadagi xarajat jami xarajatlaringizning salmoqli qismini tashkil qiladi."
        )
    elif "budjet" in q_lower:
        if dashboard.budgets_exceeded > 0:
            answer = f"Diqqat! Sizda {dashboard.budgets_exceeded} ta kategoriya bo'yicha belgilangan budjet chegarasi oshib ketgan. Xarajatlarni cheklash zarur."
        else:
            answer = f"Ajoyib! Hozirda belgilangan barcha {dashboard.budget_count} ta budjetingiz me'yorda, limitdan oshmadingiz."
    else:
        answer = (
            f"Moliyaviy tahlil: Joriy oylik xarajatlaringiz {dashboard.month_expense:,.0f} so'm, "
            f"daromadlaringiz {dashboard.month_income:,.0f} so'm (Balans: {dashboard.current_balance:,.0f} so'm). "
            f"Moliyaviy intizomni saqlash uchun barcha xarajatlarni o'z vaqtida qayd etib borishni tavsiya qilaman."
        )

    crud.log_ai_request(db, user_id=user_id, question=question, response=answer)

    return schemas.AIAskResponse(
        question=question,
        answer=answer,
        context_used=context
    )
