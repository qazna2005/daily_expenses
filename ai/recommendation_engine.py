
import pandas as pd
from pathlib import Path
from ai.rules_engine import analyze_product

BASE_DIR = Path(__file__).resolve().parent.parent
EXPENSES_FILE = BASE_DIR / "data" / "expenses.csv"


def generate_recommendations():
    expenses = pd.read_csv(EXPENSES_FILE)

    recommendations = []

    for _, expense in expenses.iterrows():
        product_name = str(expense["product"])
        amount = float(expense["amount"])

        result = analyze_product(product_name)

        if result["status"] in [
            "Kerak emas",
            "Unchalik zarur emas"
        ]:
            recommendations.append({
                "product": product_name,
                "category": result["category"],
                "amount": amount,
                "status": result["status"],
                "reason": result["reason"]
            })

    total = sum(
        item["amount"] for item in recommendations
    )

    return {
        "recommendations": recommendations,
        "recommendation_count": len(recommendations),
        "total_amount": total
    }


def print_recommendations():
    result = generate_recommendations()

    print("\nXARAJATLAR BO‘YICHA TAVSIYALAR")
    print("=" * 50)

    if not result["recommendations"]:
        print("Hozircha tavsiya qilinadigan xarajatlar yo‘q.")
    else:
        for item in result["recommendations"]:
            print(f"\nMahsulot: {item['product']}")
            print(f"Kategoriya: {item['category']}")
            print(f"Summa: {item['amount']:,.0f} so‘m")
            print(f"Status: {item['status']}")
            print(f"Izoh: {item['reason']}")

    print("\n" + "=" * 50)
    print(
        f"Tahlil qilingan xarajatlar: "
        f"{result['recommendation_count']}"
    )
    print(
        f"Tavsiya qilingan xarajatlar jami: "
        f"{result['total_amount']:,.0f} so‘m"
    )


if __name__ == "__main__":
    print_recommendations()
