from datetime import timedelta

from django.conf import settings
from django.test import Client, SimpleTestCase
from django.utils import timezone

from apps.accounts.models import Account
from apps.dashboard.models import Profile, Snapshot
from apps.nutrition.meals import Checklist
from apps.workouts.tracker import Movement, Workout


class Fitness(SimpleTestCase):
    def setUp(self):
        self.assertEqual(settings.SETTINGS_MODULE, "config.test")
        for model in [Account, Snapshot, Profile, Workout, Movement, Checklist]:
            model.drop_collection()
        self.password = "Fictional!4277"
        self.signup("alpha")
        self.details = dict(
            age=30,
            gender="male",
            weight_kg=80,
            height_cm=180,
            activity="Moderate",
            goal_weight_kg=80,
            goal="maintain",
        )

    def signup(self, name):
        self.assertEqual(
            self.client.post(
                "/signup/",
                dict(
                    username=name,
                    email=name + "@example.com",
                    password1=self.password,
                    password2=self.password,
                ),
            ).status_code,
            302,
        )

    def log(self, w):
        data = {
            "form-TOTAL_FORMS": 1,
            "form-INITIAL_FORMS": 0,
            "duration_mins": 45,
            "notes": "private",
        }
        data.update(
            {
                "form-0-" + k: v
                for k, v in dict(
                    group="Chest",
                    exercise="Custom press",
                    sets=3,
                    reps=5,
                    weight_kg=w,
                    rest_seconds=60,
                ).items()
            }
        )
        return self.client.post("/workouts/", data)

    def test_login(self):
        self.assertNotEqual(Account.objects.first().password_hash, self.password)
        self.client.post("/logout/")
        self.assertEqual(self.client.get("/api/me/context/").status_code, 403)
        self.assertEqual(
            self.client.post(
                "/login/", dict(username="alpha", password=self.password)
            ).status_code,
            302,
        )
        self.assertContains(self.client.get("/"), "alpha")
        self.assertEqual(
            Client(enforce_csrf_checks=True).post("/login/", {}).status_code, 403
        )

    def test_preview(self):
        response = self.client.post("/api/me/preview/", self.details)
        self.assertEqual(response.json()["tdee"], 2759)
        self.assertEqual(Snapshot.objects.count(), 0)

    def test_metrics(self):
        for sex, bmr in [("male", 1780), ("female", 1614)]:
            self.client.post("/profile/", dict(self.details, gender=sex))
            self.assertEqual(Profile.objects.first().targets["bmr"], bmr)
        self.assertEqual(Snapshot.objects.count(), 2)
        self.assertContains(self.client.get("/"), "1614")

    def test_workout(self):
        self.log(-5)
        self.assertFalse(Workout.objects.count())
        self.log(40)
        self.log(50)
        self.assertContains(self.client.get("/workouts/"), "New PR", count=1)
        self.assertEqual(self.client.get("/").context["volume"], 1350)
        self.assertNotContains(self.client.get("/api/me/context/"), "private")
        Workout.objects.update(set__date=timezone.now() - timedelta(days=8))
        self.assertEqual(self.client.get("/api/me/context/").json()["workouts"], [])

    def test_isolation(self):
        self.client.post("/profile/", self.details)
        self.client.post("/nutrition/", {"meal": 0})
        self.assertContains(self.client.get("/nutrition/"), "Undo")
        self.log(40)
        self.client.post("/logout/")
        self.signup("beta")
        self.assertNotContains(self.client.get("/workouts/"), "Custom press")
        self.assertEqual(
            self.client.get("/api/me/context/?user_id=1").json(),
            dict(targets=None, workouts=[]),
        )
        self.client.post("/profile/", self.details)
        self.assertNotContains(self.client.get("/nutrition/"), "Undo")

    def test_edit_and_remove(self):
        self.log(20)
        key = Workout.objects.first().pk
        url = f"/workouts/{key}/"
        self.assertContains(self.client.get(url), "Custom press")
        data = {
            "form-TOTAL_FORMS": 1,
            "form-INITIAL_FORMS": 1,
            "duration_mins": 30,
            "notes": "revised",
        }
        data.update(
            {
                "form-0-" + k: v
                for k, v in dict(
                    group="Chest",
                    exercise="Custom press",
                    sets=2,
                    reps=10,
                    weight_kg=25,
                    rest_seconds=60,
                ).items()
            }
        )
        self.assertEqual(self.client.post(url, data).status_code, 302)
        info = self.client.get("/api/me/progress/").json()
        self.assertEqual(
            (info["volume"], info["weekly_minutes"], info["weekly_sessions"]),
            (500, 30, 1),
        )
        self.client.post(url, {"delete": "yes"})
        self.assertEqual(self.client.get("/").context["volume"], 0)

    def test_restore_target(self):
        self.client.post("/profile/", self.details)
        self.client.post("/profile/", dict(self.details, weight_kg=75))
        key = Snapshot.objects(weight_kg=75).first().pk
        url = f"/measurements/{key}/delete/"
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url)
        self.assertEqual(Profile.objects.first().targets["weight_kg"], 80)
        self.assertEqual(len(self.client.get("/").context["weights"]), 1)

    def test_foreign_edits(self):
        self.log(45)
        self.client.post("/profile/", self.details)
        session = Workout.objects.first().pk
        measurement = Snapshot.objects.first().pk
        self.client.post("/logout/")
        self.signup("bravo")
        self.assertEqual(
            self.client.post(f"/workouts/{session}/", {"delete": "yes"}).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(f"/measurements/{measurement}/delete/").status_code, 404
        )
        self.assertEqual(self.client.get("/api/me/progress/").json()["history"], [])
        self.assertEqual((Workout.objects.count(), Snapshot.objects.count()), (1, 1))

    def test_password_change(self):
        new = "UpdatedSecret!380"
        self.assertEqual(
            self.client.post(
                "/password/",
                dict(old_password=self.password, new_password1=new, new_password2=new),
            ).status_code,
            302,
        )
        self.assertContains(self.client.get("/profile/"), "Password changed")
        self.client.post("/logout/")
        self.assertEqual(
            self.client.post(
                "/login/", dict(username="alpha", password=self.password)
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                "/login/", dict(username="alpha", password=new)
            ).status_code,
            302,
        )
