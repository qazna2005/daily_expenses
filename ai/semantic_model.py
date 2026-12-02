
import pandas as pd
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer
BASE_DIR = Path(__file__).resolve().parent

class SemanticExpenseModel:
    def __init__(self):
        print("AI model yuklanmoqda...")

        self.model = SentenceTransformer(
            "intfloat/multilingual-e5-small"
        )

        self.dataset = pd.read_csv(
            BASE_DIR / "data" / "ai_training_dataset.csv"
        )

        self.context_data = pd.read_csv(
            BASE_DIR / "data" / "product_context.csv"
        )

        self.names = self.dataset["product_name"].astype(str).tolist()
        self.statuses = self.dataset["status"].astype(str).tolist()
        self.reasons = self.dataset["reason"].astype(str).tolist()

        self.embeddings = self._vectorize(
            self.names, "passage: "
        )

        self.context_texts = (
            self.context_data["product_name"].astype(str)
            + " "
            + self.context_data["context"].astype(str)
        ).tolist()

        self.context_embeddings = self._vectorize(
            self.context_texts, "passage: "
        )

        print("AI model tayyor!")

    def _vectorize(self, texts, prefix):
        vectors = self.model.encode(
            [prefix + text.lower() for text in texts],
            convert_to_numpy=True
        )

        norms = np.linalg.norm(
            vectors, axis=1, keepdims=True
        )

        return vectors / np.maximum(norms, 1e-12)

    def predict(self, expense_name, k=5, threshold=0.80):
        query = expense_name.strip()

        if not query:
            return {
                "status": "Aniqlanmadi",
                "confidence": 0,
                "reason": "Xarajat nomini kiriting.",
                "similar_products": []
            }

        query_vector = self._vectorize(
            [query], "query: "
        )[0]

        # 1. Kontekstli ma'lumotlarni qidirish
        context_scores = self.context_embeddings @ query_vector
        context_index = int(np.argmax(context_scores))
        context_score = float(context_scores[context_index])

        context_row = self.context_data.iloc[context_index]

        # Mahsulot nomi aniq va kontekst yetarlicha mos bo'lsa
        if context_score >= 0.85:
            return {
                "status": context_row["status"],
                "confidence": round(context_score, 3),
                "reason": context_row["reason"],
                "similar_products": [{
                    "product_name": context_row["product_name"],
                    "status": context_row["status"],
                    "similarity": round(context_score, 3)
                }]
            }

        # 2. Asosiy datasetdan qidirish
        similarities = self.embeddings @ query_vector

        nearest_indices = np.argsort(-similarities)[:k]

        if similarities[nearest_indices[0]] < threshold:
            return {
                "status": "Aniqlanmadi",
                "confidence": round(
                    float(similarities[nearest_indices[0]]), 3
                ),
                "reason": "Mahsulot haqida qo'shimcha ma'lumot kerak.",
                "similar_products": []
            }

        votes = {}

        for i in nearest_indices:
            status = self.statuses[i]
            votes[status] = (
                votes.get(status, 0) + float(similarities[i])
            )

        predicted_status = max(votes, key=votes.get)
        best_index = int(nearest_indices[0])

        similar_products = []

        for i in nearest_indices[:3]:
            similar_products.append({
                "product_name": self.names[i],
                "status": self.statuses[i],
                "similarity": round(float(similarities[i]), 3)
            })

        return {
            "status": predicted_status,
            "confidence": round(
                float(similarities[best_index]), 3
            ),
            "reason": self.reasons[best_index],
            "similar_products": similar_products
        }


if __name__ == "__main__":
    ai = SemanticExpenseModel()

    while True:
        name = input(
            "\nXarajat nomi va maqsadini kiriting (exit - chiqish): "
        )

        if name.lower() == "exit":
            break

        result = ai.predict(name)

        print("\n--- AI NATIJASI ---")
        print("Status:", result["status"])
        print("O'xshashlik:", result["confidence"])
        print("Sabab:", result["reason"])

       
