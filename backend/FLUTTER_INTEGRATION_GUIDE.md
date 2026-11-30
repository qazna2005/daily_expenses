# Daily_expenses — Flutter Mobil Ilovasi Bilan Integratsiya Qo‘llanmasi

> **1-odam (Mobile Developer) uchun maxsus qo‘llanma**
> **Backend mas'uli:** 2-odam (FastAPI & Telegram Bot)
> **Server manzillari:**
> - Android Emulator uchun: `http://10.0.2.2:8000`
> - iOS Simulator uchun: `http://localhost:8000`
> - Haqiqiy telefon (Wi-Fi orqali): `http://192.168.X.X:8000`
> - Jonli server (Production): `https://api.dailyexpenses.uz`

---

## 1. Asosiy API Endpointlar Jadvali

| Metod | API Manzili | Vazifasi | Header |
|---|---|---|---|
| **POST** | `/auth/register` | Yangi foydalanuvchini ro'yxatdan o'tkazish | — |
| **POST** | `/auth/login` | Tizimga kirish va JWT token olish | — |
| **POST** | `/auth/telegram-login` | Telegram ID orqali to'g'ridan-to'g'ri kirish | — |
| **POST** | `/auth/link-telegram` | Bot bergan 6 xonali kod bilan akkauntni ulash | `Bearer <token>` |
| **GET** | `/auth/me` | Joriy profil ma'lumotlarini olish | `Bearer <token>` |
| **GET** | `/categories/` | Barcha xarajat va daromad toifalari | `Bearer <token>` |
| **POST** | `/expenses/` | Yangi xarajat kiritish (avtomatik AI tahlili bilan) | `Bearer <token>` |
| **GET** | `/expenses/` | Xarajatlarni ko'rish va filtrlash | `Bearer <token>` |
| **GET** | `/expenses/{id}` | Bitta xarajat tafsilotlari | `Bearer <token>` |
| **PATCH**| `/expenses/{id}` | Xarajatni qisman tahrirlash | `Bearer <token>` |
| **PUT**  | `/expenses/{id}` | Xarajatni to'liq yangilash | `Bearer <token>` |
| **DELETE**| `/expenses/{id}` | Xarajatni o'chirish | `Bearer <token>` |
| **GET** | `/reports/monthly` | Oylik to'liq hisobot va diagramma ma'lumotlari | `Bearer <token>` |
| **GET** | `/reports/daily` | Kunlik hisobot | `Bearer <token>` |
| **GET** | `/reports/weekly` | Haftalik hisobot | `Bearer <token>` |
| **GET** | `/reports/total` | Jami xarajat summasi | `Bearer <token>` |
| **POST** | `/ai/analyze/{id}` | Xarajatni AI orqali tahlil qilish va ogohlantirish | `Bearer <token>` |
| **GET** | `/ai/analyze/{id}` | Xarajatning saqlangan AI tahlilini olish | `Bearer <token>` |
| **GET** | `/dashboard` | Balans, bugungi sarf, oylik hisob-kitob | `Bearer <token>` |

---

## 2. Dart Modellar (Models)

### `models/expense.dart`
```dart
class AIAnalysis {
  final int id;
  final int expenseId;
  final String productName;
  final double price;
  final String category;
  final String necessity;
  final String? healthWarning;
  final String? recommendation;

  AIAnalysis({
    required this.id,
    required this.expenseId,
    required this.productName,
    required this.price,
    required this.category,
    required this.necessity,
    this.healthWarning,
    this.recommendation,
  });

  factory AIAnalysis.fromJson(Map<String, dynamic> json) {
    return AIAnalysis(
      id: json['id'],
      expenseId: json['expense_id'],
      productName: json['product_name'],
      price: (json['price'] as num).toDouble(),
      category: json['category'],
      necessity: json['necessity'],
      healthWarning: json['health_warning'],
      recommendation: json['recommendation'],
    );
  }
}

class Expense {
  final int id;
  final int userId;
  final int categoryId;
  final String? categoryName;
  final double amount;
  final String? description;
  final String expenseDate;
  final AIAnalysis? aiAnalysis;

  Expense({
    required this.id,
    required this.userId,
    required this.categoryId,
    this.categoryName,
    required this.amount,
    this.description,
    required this.expenseDate,
    this.aiAnalysis,
  });

  factory Expense.fromJson(Map<String, dynamic> json) {
    return Expense(
      id: json['id'],
      userId: json['user_id'],
      categoryId: json['category_id'],
      categoryName: json['category_name'],
      amount: (json['amount'] as num).toDouble(),
      description: json['description'],
      expenseDate: json['expense_date'],
      aiAnalysis: json['ai_analysis'] != null
          ? AIAnalysis.fromJson(json['ai_analysis'])
          : null,
    );
  }
}
```

---

## 3. Tayyor Dart API Xizmati (`services/api_service.dart`)

```dart
import 'dart:convert';
import 'package:http/http.dart' as http;

class ApiService {
  // Android emulator uchun 10.0.2.2, iOS uchun localhost yoki haqiqiy IP
  static const String baseUrl = "http://10.0.2.2:8000";
  static String? authToken;

  static Map<String, String> get _headers => {
        "Content-Type": "application/json",
        if (authToken != null) "Authorization": "Bearer $authToken",
      };

  // 1. Ro'yxatdan o'tish
  static Future<Map<String, dynamic>> register(
      String name, String email, String password) async {
    final response = await http.post(
      Uri.parse("$baseUrl/auth/register"),
      headers: {"Content-Type": "application/json"},
      body: jsonEncode({"name": name, "email": email, "password": password}),
    );
    final data = jsonDecode(utf8.decode(response.bodyBytes));
    if (response.statusCode == 201) {
      authToken = data['access_token'];
    }
    return data;
  }

  // 2. Login
  static Future<Map<String, dynamic>> login(String email, String password) async {
    final response = await http.post(
      Uri.parse("$baseUrl/auth/login"),
      headers: {"Content-Type": "application/json"},
      body: jsonEncode({"email": email, "password": password}),
    );
    final data = jsonDecode(utf8.decode(response.bodyBytes));
    if (response.statusCode == 200) {
      authToken = data['access_token'];
    }
    return data;
  }

  // 3. Xarajat qo'shish (avtomatik AI tahlili bilan)
  static Future<Map<String, dynamic>> addExpense({
    required int categoryId,
    required double amount,
    String? description,
    String? expenseDate,
  }) async {
    final response = await http.post(
      Uri.parse("$baseUrl/expenses/?auto_analyze=true"),
      headers: _headers,
      body: jsonEncode({
        "category_id": categoryId,
        "amount": amount,
        "description": description,
        if (expenseDate != null) "expense_date": expenseDate,
      }),
    );
    return jsonDecode(utf8.decode(response.bodyBytes));
  }

  // 4. Xarajatlar ro'yxatini olish
  static Future<List<dynamic>> getExpenses({
    String? search,
    int? categoryId,
    String? startDate,
    String? endDate,
  }) async {
    final uri = Uri.parse("$baseUrl/expenses/").replace(queryParameters: {
      if (search != null) "search": search,
      if (categoryId != null) "category_id": categoryId.toString(),
      if (startDate != null) "start_date": startDate,
      if (endDate != null) "end_date": endDate,
    });
    final response = await http.get(uri, headers: _headers);
    return jsonDecode(utf8.decode(response.bodyBytes));
  }

  // 5. Xarajatni tahrirlash (PATCH)
  static Future<Map<String, dynamic>> patchExpense(
      int id, Map<String, dynamic> updateFields) async {
    final response = await http.patch(
      Uri.parse("$baseUrl/expenses/$id"),
      headers: _headers,
      body: jsonEncode(updateFields),
    );
    return jsonDecode(utf8.decode(response.bodyBytes));
  }

  // 6. Xarajatni o'chirish
  static Future<bool> deleteExpense(int id) async {
    final response = await http.delete(
      Uri.parse("$baseUrl/expenses/$id"),
      headers: _headers,
    );
    return response.statusCode == 200;
  }

  // 7. Oylik hisobot (GET /reports/monthly)
  static Future<Map<String, dynamic>> getMonthlyReport([String? month]) async {
    final uri = Uri.parse("$baseUrl/reports/monthly").replace(queryParameters: {
      if (month != null) "month": month,
    });
    final response = await http.get(uri, headers: _headers);
    return jsonDecode(utf8.decode(response.bodyBytes));
  }

  // 8. AI tahlilini chaqirish (POST /ai/analyze/{id})
  static Future<Map<String, dynamic>> analyzeExpense(int id) async {
    final response = await http.post(
      Uri.parse("$baseUrl/ai/analyze/$id"),
      headers: _headers,
    );
    return jsonDecode(utf8.decode(response.bodyBytes));
  }

  // 9. Telegram bot bilan bog'lash (Bot bergan 6 xonali kod bilan)
  static Future<Map<String, dynamic>> linkTelegram(String linkCode) async {
    final response = await http.post(
      Uri.parse("$baseUrl/auth/link-telegram"),
      headers: _headers,
      body: jsonEncode({"link_code": linkCode}),
    );
    return jsonDecode(utf8.decode(response.bodyBytes));
  }
}
```

---

## 4. Telegram Bot Bilan Bog‘lanish Ekrani Namuna (Flutter)

Foydalanuvchi Telegram botdan (masalan: `@DailyExpensesBot`) `/link` orqali 6 xonali kod oladi va ilovada kiritadi:

```dart
void onLinkTelegramPressed(BuildContext context, String code) async {
  try {
    final result = await ApiService.linkTelegram(code);
    if (result['success'] == true) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text("Telegram hisobingiz muvaffaqiyatli bog'landi!")),
      );
    }
  } catch (e) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text("Xatolik: Kod noto'g'ri")),
    );
  }
}
```
Endi foydalanuvchi qayerda xarajat kiritsa (Telegram botda yoki Flutter ilovasida), ikkalasida ham bir vaqtda aks etadi!
