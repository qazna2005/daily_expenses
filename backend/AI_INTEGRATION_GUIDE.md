# Daily_expenses — AI Moduli Bilan Integratsiya Qo‘llanmasi

> **3-odam (AI Developer) uchun maxsus qo‘llanma**
> **Backend mas'uli:** 2-odam (FastAPI & Telegram Bot)
> **Ulanish protokoli:** REST API (HTTP POST)
> **Standart port:** `8001` (yoki tashqi server URL)

---

## 1. Vazifa va Maqsad

6-topshiriq talabiga binoan:
Backend 3-odam yaratgan AI moduliga xarajat ma'lumotlarini uzatadi.
AI modul quyidagi tahlillarni bajarishi kerak:
1. **Mahsulot nomi:** (izoh yoki toifadan aniqlangan nom)
2. **Narx:** Foydalanuvchi kiritgan summa
3. **Kategoriya:** Xarajat toifasi
4. **Xarajatning zarurligi:** `Zarur`, `O'rtacha zarur`, `Ixtiyoriy`, `Isrof / Salomatlikka zararli`
5. **Sog‘liq yoki xavfsizlik bilan bog‘liq ogohlantirishlar:**
   - Tamaki, alkogol, nosvoy, vape (sog'liqqa yuqori xavf ogohlantirishi)
   - Energetik ichimliklar (kofein, yurak va qon bosimi xavfi)
   - Fast-food (trans-yog'lar, semirish xavfi)
   - Dori-darmon (faqat shifokor tavsiyasi bilan qabul qilish eslatmasi)
6. **Shaxsiy moliyaviy tavsiya:** Tejamkorlik va budjet nazorati bo'yicha maslahat.

Natija Backend orqali **Flutter ilovasi** va **Telegram botga** yetkaziladi.

---

## 2. API Shartnomasi (Contract)

### Backenddan AI moduliga yuboriladigan so‘rov:
- **Metod:** `POST`
- **URL:** `${AI_SERVICE_URL}/analyze` (masalan: `http://localhost:8001/analyze`)
- **Headers:** `Content-Type: application/json`

```json
{
  "expense_id": 142,
  "user_id": 5,
  "product_name": "Lavash va kola",
  "price": 38000.0,
  "category": "Oziq-ovqat",
  "description": "Do'stlar bilan tushlikda lavash va kola",
  "expense_date": "2026-11-09"
}
```

### AI modulidan kutiladigan javob (Response JSON):
```json
{
  "product_name": "Lavash va kola",
  "price": 38000.0,
  "category": "Oziq-ovqat",
  "necessity": "Ixtiyoriy / Fast-food",
  "health_warning": "⚠️ Tez-tez fast-food va gazli shirin ichimliklar iste'mol qilish oshqozon faoliyatiga salbiy ta'sir ko'rsatadi va ortiqcha vaznga olib keladi.",
  "recommendation": "Uydan tayyorlangan sog'lom taom iste'mol qilish orqali oylik budjetingizning 40% ini tejashingiz mumkin."
}
```

---

## 3. 3-Odam Uchun Tayyor Standalone AI Server Namunasi (`ai_server_template.py`)

3-odam quyidagi kodni ishga tushirishi kifoya:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Daily Expenses AI Engine")

class ExpenseAnalyzeInput(BaseModel):
    expense_id: int
    user_id: int
    product_name: str
    price: float
    category: str
    description: str | None = None
    expense_date: str | None = None

class ExpenseAnalyzeOutput(BaseModel):
    product_name: str
    price: float
    category: str
    necessity: str
    health_warning: str | None = None
    recommendation: str

@app.post("/analyze", response_model=ExpenseAnalyzeOutput)
def analyze(data: ExpenseAnalyzeInput):
    text = f"{data.product_name} {data.description or ''}".lower()

    # 1. AI tahlil mantig'i
    if any(w in text for w in ["sigaret", "tamaki", "nosvoy", "vape", "aroq", "pivo"]):
        necessity = "Isrof / Sog'liqqa zararli"
        warning = "⚠️ DIQQAT: Tamaki va alkogol yurak va nafas yo'llari xastaliklarini keltirib chiqaradi. Bu xarajatdan butunlay voz kechish lozim!"
        advice = f"Ushbu zararli odatni to'xtatish orqali oyiga kamida {data.price * 30:,.0f} so'm mablag'ni va sog'ligingizni saqlab qolasiz."
    elif any(w in text for w in ["energetik", "flash", "redbull", "monster"]):
        necessity = "Ixtiyoriy / Zararli"
        warning = "⚠️ Kofein va shakar miqdori yuqori! Yurak urishini tezlashtiradi."
        advice = "Energetik o'rniga tabiiy sharbat yoki toza suv iching."
    else:
        necessity = "Zarur"
        warning = None
        advice = "Xarajatni doimiy qayd etib borish oylik moliyaviy barqarorlikni ta'minlaydi."

    return ExpenseAnalyzeOutput(
        product_name=data.product_name,
        price=data.price,
        category=data.category,
        necessity=necessity,
        health_warning=warning,
        recommendation=advice
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
```

Ishga tushirish:
```bash
python ai_server_template.py
```
Backend `.env` faylida `AI_SERVICE_URL=http://localhost:8001` bo'lsa, barcha tahlillar avtomatik ravishda ushbu AI serveriga yo'naltiriladi!
