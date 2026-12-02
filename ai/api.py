
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional

from ai.ai_core import analyze_product

app = FastAPI(title="Daily Expenses AI API")


class ExpenseAnalyzeInput(BaseModel):
    expense_id: int
    user_id: int
    product_name: str
    price: float
    category: str
    description: Optional[str] = None
    expense_date: Optional[str] = None


@app.post("/analyze")
def analyze_expense(data: ExpenseAnalyzeInput):

    result = analyze_product(
        product_name=data.product_name,
        category=data.category
    )

    status = result["status"]

    status_mapping = {
        "Kerak": ("Zarur", 2),
        "Kerak emas": ("Ixtiyoriy", 0),
        "Unchalik zarur emas": ("O'rtacha zarur", 1),
        "Aniqlashtirish kerak": ("Aniqlashtirish kerak", None),
        "Aniqlanmadi": ("Aniqlanmadi", None)
    }

    necessity, classification = status_mapping.get(
        status,
        ("Aniqlanmadi", None)
    )

    return {
        "product_name": data.product_name,
        "price": data.price,
        "category": data.category,
        "necessity": necessity,
        "classification": classification,
        "health_warning": None,
        "recommendation": result["reason"],
        "ai_status": status,
        "ai_source": result["source"]
    }


@app.get("/")
def home():
    return {
        "message": "Daily Expenses AI ishlayapti!"
    }
