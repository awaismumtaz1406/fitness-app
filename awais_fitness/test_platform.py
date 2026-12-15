from datetime import timedelta

from django.core import mail
from django.test import Client, SimpleTestCase
from django.utils import timezone
from mongoengine.connection import get_db

from apps.dashboard.metrics import calculate, category, levels
from apps.dashboard.models import Snapshot


class Platform(SimpleTestCase):
    def setUp(self):
        from django.conf import settings

        self.assertEqual(settings.SETTINGS_MODULE, "config.test")
        db = get_db()
        self.assertEqual(db.name, "fitness_test")
        for name in db.list_collection_names():
            db[name].delete_many({})
        self.credentials = dict(
            username="islamabad",
            email="member@example.com",
            password1="UniquePassword!36",
            password2="UniquePassword!36",
        )
        self.assertEqual(
            self.client.post("/signup/", self.credentials).status_code, 302
        )
        self.details = dict(
            age=30,
            gender="male",
            weight_kg=80,
            height_cm=180,
            activity="Moderate",
            goal_weight_kg=70,
            goal="maintain",
        )

    def api(self, path, data=None, method="post", status=200):
        response = getattr(self.client, method)(
            "/api/me/" + path + "/", data, content_type="application/json"
        )
        self.assertEqual(response.status_code, status, response.content[:300])
        return response.json() if status != 204 else None

    def test_account(self):
        for changes in [
            dict(username="ISLAMABAD", email="a@example.com"),
            dict(username="other", email="MEMBER@example.com"),
            dict(email="abc"),
            dict(password1="123", password2="123"),
            dict(username="bad name"),
        ]:
            self.assertContains(
                Client().post("/signup/", dict(self.credentials, **changes)),
                "errorlist",
            )
        stolen = self.client.cookies["sessionid"].value
        self.client.post("/logout/")
        self.client.cookies["sessionid"] = stolen
        self.assertEqual(self.client.get("/profile/").status_code, 302)
        self.client.post("/forgot/", dict(email=self.credentials["email"]))
        link = mail.outbox[0].body.splitlines()[-1]
        self.assertEqual(
            self.client.post(
                link, dict(new_password1="Safer!New943", new_password2="Safer!New943")
            ).status_code,
            302,
        )
        self.assertEqual(self.client.get(link).status_code, 404)
        for i in range(11):
            response = self.client.post(
                "/login/", dict(username="wrong", password="wrong")
            )
        self.assertEqual(response.status_code, 429)

    def test_profile(self):
        for activity, multiplier in levels.items():
            self.assertEqual(
                calculate(dict(self.details, activity=activity))["tdee"],
                round(1780 * multiplier),
            )
        self.assertEqual(
            [category(x) for x in (18.49, 18.5, 25, 30)],
            ["Underweight", "Normal", "Overweight", "Obese"],
        )
        for bad in [
            dict(height_cm=0),
            dict(weight_kg=0),
            dict(age=17),
            dict(goal_weight_kg=-2),
        ]:
            self.api("profile", dict(self.details, **bad), "patch", 400)
        self.api("profile", self.details, "patch")
        p = self.api("profile", dict(full_name="Test", goal="cut"), "patch")
        self.assertEqual((p["calories"], p["macros"]["protein"]), (2483, 186))
        self.assertEqual(Snapshot.objects.count(), 1)
        row = self.api("measurements", dict(weight_kg=78), status=201)
        path = "measurements/" + row["id"]
        self.api(path, dict(weight_kg=77), "patch")
        self.assertEqual(self.api("profile", method="get")["weight_kg"], 77)
        self.api(path, method="delete", status=204)
        self.assertEqual(self.api("profile", method="get")["full_name"], "Test")

    def test_water(self):
        self.assertEqual(self.api("water", method="get")["amount_ml"], 0)
        for path, total in [
            ("increment", 250),
            ("increment", 500),
            ("decrement", 250),
            ("decrement", 0),
            ("decrement", 0),
        ]:
            self.assertEqual(self.api("water/" + path, {})["amount_ml"], total)
        self.assertEqual(
            self.api("water/increment", dict(amount_ml=3000))["percent"], 120
        )
        from unittest.mock import patch

        tomorrow = timezone.localdate() + timedelta(days=1)
        with patch("apps.nutrition.services.timezone.localdate", return_value=tomorrow):
            self.assertEqual(self.api("water", method="get")["amount_ml"], 0)
        self.assertEqual(self.api("water", method="get")["amount_ml"], 3000)
        self.assertEqual(self.api("water/reset", {})["amount_ml"], 0)
        self.api("water/increment", dict(amount_ml=-1), status=400)

    def test_sessions(self):
        def session(load, day, category="Strength"):
            return self.api(
                "workouts",
                dict(
                    category=category,
                    date_logged=str(timezone.localdate() - timedelta(days=day)),
                    duration_mins=20,
                    calories_burned=30,
                    exercises=[
                        dict(
                            exercise="PRESS" if day else "press",
                            weight_kg=load,
                            sets=2,
                            reps=5,
                        ),
                        dict(exercise="Run"),
                    ],
                ),
                status=201,
            )

        latest = session(30, 0)
        self.assertFalse(latest["exercises"][0]["pr"])
        first = session(20, 2)
        middle = session(30, 1)
        path = "workouts/" + middle["id"]
        self.assertTrue(middle["exercises"][0]["pr"])
        self.assertFalse(
            self.api("workouts/" + latest["id"], method="get")["exercises"][0]["pr"]
        )
        self.api(path, dict(duration_mins=0), "patch", 400)
        self.api(path, dict(category="Cardio"), "patch")
        self.assertEqual(
            len(
                self.client.get("/api/me/workouts/?category=Cardio&q=press").json()[
                    "results"
                ]
            ),
            1,
        )
        self.api(path, method="delete", status=204)
        stats = self.api("dashboard", method="get")
        self.assertEqual(
            (stats["volume"], stats["personal_records"], stats["today"]["burned"]),
            (500, 1, 30),
        )
        self.api("workouts/" + first["id"], method="delete", status=204)
        self.assertEqual(self.api("dashboard", method="get")["personal_records"], 0)
        self.api("workouts/bad", method="get", status=404)

    def test_nutrition(self):
        self.api("profile", self.details, "patch")
        self.client.post("/nutrition/", {"meal": 0})
        self.assertEqual(self.api("dashboard", method="get")["today"]["consumed"], 0)
        data = dict(
            meal_name="Eggs",
            meal_type="Breakfast",
            calories=230,
            protein_g=10,
            carbs_g=12,
            fats_g=6,
        )
        self.api("nutrition", dict(data, calories=-1), status=400)
        row = self.api("nutrition", data, status=201)
        path = "nutrition/" + row["id"]
        self.api(path, dict(calories=270), "patch")
        self.api("nutrition", dict(data, meal_type="Lunch"), status=201)
        self.assertEqual(
            len(
                self.client.get("/api/me/nutrition/?meal_type=Lunch").json()["results"]
            ),
            1,
        )
        summary = self.api("dashboard", method="get")["today"]
        self.assertEqual(
            (
                summary["consumed"],
                summary["net"],
                summary["remaining"],
                summary["macros"]["protein_g"],
            ),
            (500, 500, 2259, 20),
        )
        chart = self.client.get("/api/me/progress/?days=7").json()
        self.assertEqual(len(chart["daily"]), 7)
        self.assertIsNone(chart["daily"][0]["weight"])
        self.assertEqual(chart["distribution"], [20, 24, 12])
        self.api(path, method="delete", status=204)
        self.assertEqual(self.api("dashboard", method="get")["today"]["consumed"], 230)

    def test_coach(self):
        from unittest.mock import patch

        url = "/ai/api/chat/"

        def send(data):
            return self.client.post(url, data, content_type="application/json")

        self.assertEqual(Client().post(url).status_code, 403)
        for bad in (
            "{",
            [],
            dict(message=" "),
            dict(message="a" * 1001),
            dict(message="hi", user_id=1),
        ):
            self.assertEqual(send(bad).status_code, 400)
        question = dict(message="Protein?")
        self.assertEqual(send(question).status_code, 503)
        with (
            self.settings(GEMINI_API_KEY="test", GEMINI_MODEL="mock"),
            patch("apps.ai_coach.views.generate") as generate,
        ):
            self.assertEqual(send(question).status_code, 403)
            question["consent"] = True
            generate.return_value = "Answer"
            self.assertEqual(send(question).json()["reply"], "Answer")
            self.assertNotIn("email", str(generate.call_args))
            for error in (TimeoutError(), RuntimeError()):
                generate.side_effect = error
                self.assertEqual(send(question).status_code, 503)
