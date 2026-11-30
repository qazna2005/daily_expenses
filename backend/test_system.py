import os
os.environ["TESTING"] = "1"

import unittest
from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import inspect

from main import app
from database import get_db
from test_database import TestSessionLocal, test_engine, create_test_tables
import models
import crud
from bot_old import QUICK_EXPENSE_PATTERN, detect_category_by_keywords

class DailyExpensesSystemTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Jadvallar faqat daily_expenses_test bazasida yaratiladi.
        create_test_tables()



        def override_get_db():
            db = TestSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        cls.client = TestClient(app)
        cls.db = TestSessionLocal()
        crud.seed_categories(cls.db)

        cls.test_email = f"test_user_{date.today().strftime('%Y%m%d')}@example.com"
        cls.test_password = "SecurePassword123!"
        cls.test_name = "Sardorbek Test"
        cls.test_tg_id = 998901234

    @classmethod
    def tearDownClass(cls):
        # Test foydalanuvchisi va unga tegishli yozuvlar faqat test bazasidan tozalanadi.
        try:
            tg_user = (
                cls.db.query(models.TelegramUser)
                .filter(models.TelegramUser.telegram_id == cls.test_tg_id)
                .first()
            )
            if tg_user:
                cls.db.delete(tg_user)
                cls.db.commit()

            user = (
                cls.db.query(models.User)
                .filter(models.User.email == cls.test_email)
                .first()
            )
            if user:
                for model_cls in (
                    getattr(models, "AIAnalysis", None),
                    getattr(models, "Expense", None),
                    getattr(models, "Income", None),
                    getattr(models, "Budget", None),
                    getattr(models, "AIRequest", None),
                ):
                    if model_cls is not None and hasattr(model_cls, "user_id"):
                        cls.db.query(model_cls).filter(
                            model_cls.user_id == user.id
                        ).delete(synchronize_session=False)
                cls.db.delete(user)
                cls.db.commit()
        finally:
            cls.db.close()
            app.dependency_overrides.pop(get_db, None)
            cls.client.close()



    def test_01_database_tables_exist(self):
        tables = inspect(test_engine).get_table_names()
        required_tables = ["users", "expenses", "categories", "ai_analyses", "telegram_users"]
        for table in required_tables:
            self.assertIn(table, tables, f"Jadval topilmadi: {table}")
        print("\n[OK] Test bazasida asosiy jadvallar mavjud.")

    def test_02_register_and_login(self):
        existing = (
            self.db.query(models.User)
            .filter(models.User.email == self.test_email)
            .first()
        )
        if existing:
            self.db.delete(existing)
            self.db.commit()

        res = self.client.post("/auth/register", json={
            "name": self.test_name,
            "email": self.test_email,
            "password": self.test_password,
        })
        self.assertEqual(res.status_code, 201, res.text)
        data = res.json()
        self.assertIn("access_token", data)



        res_login = self.client.post("/auth/login", json={
            "email": self.test_email,
            "password": self.test_password,
        })
        self.assertEqual(res_login.status_code, 200, res_login.text)
        self.__class__.token = res_login.json()["access_token"]
        self.__class__.user_id = res_login.json()["user_id"]



        res_me = self.client.get(
            "/auth/me", headers={"Authorization": f"Bearer {self.token}"}
        )
        self.assertEqual(res_me.status_code, 200, res_me.text)
        self.assertEqual(res_me.json()["email"], self.test_email)
        print("[OK] Register, login va JWT autentifikatsiyasi.")

    def test_03_telegram_linking(self):
        crud.get_or_create_telegram_user(
            self.db, telegram_id=self.test_tg_id, username="test_tg_user"
        )
        code = crud.generate_telegram_link_code(self.db, self.test_tg_id)
        self.assertEqual(len(code), 6)



        res = self.client.post(
            "/auth/link-telegram",
            headers={"Authorization": f"Bearer {self.token}"},
            json={"link_code": code},
        )
        self.assertEqual(res.status_code, 200, res.text)
        self.assertTrue(res.json()["success"])



        res_tg_login = self.client.post(
            "/auth/telegram-login", json={"telegram_id": self.test_tg_id}
        )
        self.assertEqual(res_tg_login.status_code, 200, res_tg_login.text)
        self.assertIn("access_token", res_tg_login.json())
        print("[OK] Telegram akkauntni bog'lash va Telegram login.")

    def test_04_expense_crud(self):
        cat_res = self.client.get("/categories/?type=expense")
        self.assertEqual(cat_res.status_code, 200, cat_res.text)

        categories = cat_res.json()
        self.assertGreater(len(categories), 0)

        cat_id = categories[0]["id"]


        res_add = self.client.post(
            "/expenses/",
            headers={"Authorization": f"Bearer {self.token}"},
            json={
                "category_id": cat_id,
                "amount": 45000.0,
                "description": "Tushlik va salat",
                "expense_date": str(date.today()),
            },
        )
        self.assertEqual(res_add.status_code, 201, res_add.text)
        expense_data = res_add.json()
        expense_id = expense_data["id"]
        self.__class__.expense_id = expense_id
        self.assertEqual(float(expense_data["amount"]), 45000.0)



        res_list = self.client.get(
            "/expenses/", headers={"Authorization": f"Bearer {self.token}"}
        )
        self.assertEqual(res_list.status_code, 200, res_list.text)
        self.assertGreater(len(res_list.json()), 0)



        res_patch = self.client.patch(
            f"/expenses/{expense_id}",
            headers={"Authorization": f"Bearer {self.token}"},
            json={"amount": 50000.0, "description": "Tahrirlangan tushlik"},
        )
        self.assertEqual(res_patch.status_code, 200, res_patch.text)
        self.assertEqual(float(res_patch.json()["amount"]), 50000.0)
        self.assertEqual(res_patch.json()["description"], "Tahrirlangan tushlik")



        res_total = self.client.get(
            "/reports/total", headers={"Authorization": f"Bearer {self.token}"}
        )
        self.assertEqual(res_total.status_code, 200, res_total.text)
        self.assertGreaterEqual(float(res_total.json()["total_expense"]), 50000.0)
        print("[OK] Xarajat qo'shish, ko'rish, tahrirlash va jami hisob.")



    def test_05_ai_analysis_and_health_warning(self):
        cat_res = self.client.get("/categories/?type=expense")
        self.assertEqual(cat_res.status_code, 200, cat_res.text)
        cat_id = cat_res.json()[0]["id"]

        res_harmful = self.client.post(
            "/expenses/",
            headers={"Authorization": f"Bearer {self.token}"},
            json={
                "category_id": cat_id,
                "amount": 25000.0,
                "description": "Tamaki mahsuloti",
                "expense_date": str(date.today()),
            },
        )
        self.assertEqual(res_harmful.status_code, 201, res_harmful.text)
        harmful_exp_id = res_harmful.json()["id"]



        res_ai = self.client.post(
            f"/ai/analyze/{harmful_exp_id}",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(res_ai.status_code, 200, res_ai.text)
        ai_data = res_ai.json()
        self.assertEqual(ai_data["expense_id"], harmful_exp_id)
        self.assertTrue(ai_data.get("necessity"))
        self.assertIsNotNone(ai_data.get("health_warning"))



        res_saved = self.client.get(
            f"/ai/analyze/{harmful_exp_id}",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        self.assertEqual(res_saved.status_code, 200, res_saved.text)
        self.assertEqual(res_saved.json()["id"], ai_data["id"])
        print("[OK] AI tahlil va natijaning bazada saqlanishi.")

    def test_06_reports(self):
        headers = {"Authorization": f"Bearer {self.token}"}

        res_monthly = self.client.get("/reports/monthly", headers=headers)
        self.assertEqual(res_monthly.status_code, 200, res_monthly.text)
        monthly_data = res_monthly.json()
        self.assertIn("total_expense", monthly_data)
        self.assertIn("category_breakdown", monthly_data)



        res_daily = self.client.get("/reports/daily", headers=headers)
        self.assertEqual(res_daily.status_code, 200, res_daily.text)



        res_weekly = self.client.get("/reports/weekly", headers=headers)
        self.assertEqual(res_weekly.status_code, 200, res_weekly.text)
        print("[OK] Kunlik, haftalik va oylik hisobot endpointlari.")

    def test_07_telegram_bot_quick_entry(self):
        sample_text = "35000 tushlik va lavash"
        match = QUICK_EXPENSE_PATTERN.match(sample_text)
        self.assertIsNotNone(match)

        amount = float(match.group(1).replace(" ", ""))
        description = match.group(2)
        category = detect_category_by_keywords(description)

        self.assertEqual(amount, 35000.0)
        self.assertEqual(category, "Oziq-ovqat")
        self.assertEqual(detect_category_by_keywords("benzin zapravka"), "Transport")
        self.assertEqual(detect_category_by_keywords("analgin apteka"), "Sog‘liq")
        print("[OK] Telegram bot tezkor xarajat matnini tahlil qiladi.")



if __name__ == "__main__":
    unittest.main()
