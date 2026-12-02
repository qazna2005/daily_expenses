
from ai.rules_engine import analyze_product as analyze_by_rules
from ai.rules_engine import load_rules, get_product_category

from ai.semantic_model import SemanticExpenseModel


# AI model faqat bir marta yuklanadi
_semantic_model = None

ALLOWED_STATUSES = [
    "Kerak",
    "Kerak emas",
    "Unchalik zarur emas",
]


def get_semantic_model():
    global _semantic_model

    if _semantic_model is None:
        _semantic_model = SemanticExpenseModel()

    return _semantic_model


def analyze_product(product_name, category=None):
    product_name = str(product_name).strip()

    if not product_name:
        return {
            "product": "",
            "category": category or "Aniqlanmagan",
            "status": "Aniqlanmadi",
            "reason": "Mahsulot nomini kiriting.",
            "source": "validation",
            "confidence": None,
            "similar_products": []
        }

    # 1. Avval aniq qoidalarni tekshiramiz
    rules = load_rules()

    found = rules[
        rules["product_name"].astype(str).str.strip().str.casefold()
        == product_name.casefold()
    ]

    if not found.empty:
        result = analyze_by_rules(product_name, category)

        return {
            "product": product_name,
            "category": result["category"],
            "status": result["status"],
            "reason": result["reason"],
            "source": "rules",
            "confidence": None,
            "similar_products": []
        }

    # 2. Aniq qoida topilmasa, semantic modelga murojaat qilamiz
    try:
        model = get_semantic_model()
        result = model.predict(product_name)

        status = result.get("status", "Aniqlanmadi")

        if status not in ALLOWED_STATUSES:
            status = "Aniqlanmadi"

        return {
            "product": product_name,
            "category": category or get_product_category(product_name),
            "status": status,
            "reason": result.get("reason", ""),
            "source": "semantic_model",
            "confidence": result.get("confidence"),
            "similar_products": result.get("similar_products", [])
        }

    except Exception as error:
        return {
            "product": product_name,
            "category": category or get_product_category(product_name),
            "status": "Aniqlanmadi",
            "reason": f"AI tahlilida xatolik: {error}",
            "source": "error",
            "confidence": None,
            "similar_products": []
        }
