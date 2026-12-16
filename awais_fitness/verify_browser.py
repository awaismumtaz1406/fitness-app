"""Local real-Mongo regression. A new random database is used for every run."""

import os
import secrets
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright
from pymongo import MongoClient

base = "http://127.0.0.1:8000"
name = "awais_e2e_" + secrets.token_hex(12)
uri = "mongodb://127.0.0.1:27017/"
env = dict(
    os.environ,
    DEBUG="True",
    SECRET_KEY=secrets.token_urlsafe(64),
    MONGODB_NAME=name,
    MONGODB_URI=uri,
    GEMINI_API_KEY="",
    ALLOWED_HOSTS="127.0.0.1",
)
evidence = Path("evidence")
evidence.mkdir(exist_ok=True)


def start():
    global server
    server = subprocess.Popen(
        [sys.executable, "manage.py", "runserver", "127.0.0.1:8000", "--noreload"],
        env=env,
        stdout=log,
        stderr=log,
    )
    for _ in range(60):
        if server.poll() is not None:
            raise RuntimeError("Server exited")
        try:
            with urlopen(base + "/health/", timeout=1) as r:
                if r.status == 200:
                    return
        except OSError:
            time.sleep(0.4)
    raise RuntimeError("No healthy development server")


def stop():
    if server.poll() is None:
        server.terminate()
        server.wait(timeout=10)


def journey(p):
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport=dict(width=1366, height=950))
    page.set_default_timeout(12000)
    failures = []
    page.on("pageerror", lambda e: failures.append(str(e)))
    page.on("console", lambda m: failures.append(m.text) if m.type == "error" else None)
    page.on(
        "response",
        lambda r: failures.append((r.url, r.status)) if r.status >= 400 else None,
    )
    page.on(
        "requestfailed",
        lambda r: (
            failures.append((r.url, r.failure))
            if "ABORTED" not in str(r.failure)
            else None
        ),
    )

    def go(path):
        page.goto(base + path, wait_until="networkidle")

    def click(text):
        page.get_by_text(text, exact=True).first.click()

    def fill(**values):
        for key, value in values.items():
            page.locator('[name="' + key + '"]').first.fill(str(value))

    def see(s):
        page.get_by_text(s).first.wait_for()

    def wait_reload(text):
        with page.expect_navigation(wait_until="networkidle"):
            page.get_by_role("button", name=text, exact=True).first.click()

    password = secrets.token_urlsafe(20)

    def signup(user):
        fill(
            username=user,
            email=user + "@example.com",
            password1=password,
            password2=password,
        )
        wait_reload("Create account")

    def login():
        fill(username="demo", password=password)
        wait_reload("Sign in")

    def workout(weight):
        fill(duration_mins=30, calories_burned=120)
        fill(
            **{
                "form-0-exercise": "Press",
                "form-0-sets": 3,
                "form-0-reps": 6,
                "form-0-weight_kg": weight,
            }
        )
        wait_reload("Save workout")

    def meal(kind, cal):
        page.select_option("#id_meal_type", kind)
        fill(
            meal_name=kind + " plate", calories=cal, protein_g=15, carbs_g=20, fats_g=6
        )
        wait_reload("Save meal")

    try:
        for path in ("/", "/signup/", "/login/", "/forgot/"):
            go(path)
            for width in [320, 375, 768, 1024, 1366, 1920]:
                page.set_viewport_size(dict(width=width, height=960))
                if page.evaluate("document.documentElement.scrollWidth>innerWidth"):
                    failures.append((path, width))
        page.set_viewport_size(dict(width=1366, height=950))
        go("/")
        page.locator('a[href="/signup/"]').click()
        signup("demo")
        wait_reload("Sign out")
        login()
        click("Set up profile")
        fill(
            full_name="Test Member",
            age=30,
            weight_kg=80,
            height_cm=180,
            goal_weight_kg=75,
        )
        page.select_option("#id_activity", "Moderate")
        see("TDEE 2759")
        wait_reload("Calculate & save")
        see("24.7")
        go("/profile/")
        page.fill("[data-api] input", "79")
        wait_reload("Add measurement")
        go("/workouts/")
        workout(40)
        workout(50)
        see("New PR")
        click("Edit session")
        fill(duration_mins=45)
        wait_reload("Save changes")
        see("45 min")
        page.get_by_text("Edit session").last.click()
        page.on("dialog", lambda d: d.accept())
        wait_reload("Delete session")
        assert not page.get_by_text("New PR").count()
        print("Profile, measurements, session CRUD and PR passed", flush=True)
        go("/nutrition/")
        meal("Breakfast", 310)
        meal("Lunch", 490)
        see("800 /")
        click("Edit")
        fill(calories=500)
        wait_reload("Save meal")
        see("810 /")
        wait_reload("Delete")
        see("310 /")
        go("/")
        for text, total in [("+250 ml", 250), ("+250 ml", 500), ("−250 ml", 250)]:
            page.get_by_role("button", name=text, exact=True).first.click()
            page.wait_for_function(
                "n=>document.querySelector('#intake').textContent===String(n)",
                arg=total,
            )
            page.wait_for_load_state("networkidle")
        see("190")
        page.wait_for_function("document.querySelectorAll('canvas').length===6")
        page.locator("#coach summary").click()
        see("AI Coach is currently unavailable")
        wait_reload("Sign out")
        login()
        see("310")
        stop()
        start()
        go("/")
        see("310")
        assert page.inner_text("#intake") == "250"
        print(
            "Meals, water, dashboard, charts, AI unavailable, login and restart passed",
            flush=True,
        )
        for path in (
            "/",
            "/workouts/",
            "/profile/",
            "/nutrition/",
            "/water/",
            "/progress/",
            "/ai/",
            "/settings/",
            "/password/",
        ):
            go(path)
            for width in [320, 375, 768, 1024, 1366, 1920]:
                page.set_viewport_size(dict(width=width, height=960))
                page.wait_for_timeout(150)
                overflow = page.evaluate(
                    "document.documentElement.scrollWidth-innerWidth"
                )
                if overflow > 0:
                    failures.append((path, width, overflow))
                if path == "/" and width in [375, 1366]:
                    page.screenshot(
                        path=str(evidence / f"dashboard-{width}.png"), full_page=True
                    )
        session_id = page.request.get(base + "/api/me/workouts/").json()["results"][0][
            "id"
        ]
        meal_id = page.request.get(base + "/api/me/nutrition/").json()["results"][0][
            "id"
        ]
        wait_reload("Sign out")
        go("/signup/")
        signup("second")
        for path in ("workouts/" + session_id, "nutrition/" + meal_id):
            assert page.request.get(base + "/api/me/" + path + "/").status == 404
        assert page.request.get(base + "/api/me/water/").json()["amount_ml"] == 0
        cookies = "; ".join(
            c["name"] + "=" + c["value"] for c in page.context.cookies()
        )
        token = next(
            c["value"] for c in page.context.cookies() if c["name"] == "csrftoken"
        )

        def increment(_):
            from urllib.request import Request

            req = Request(
                base + "/api/me/water/increment/",
                data=b"{}",
                headers={
                    "Cookie": cookies,
                    "X-CSRFToken": token,
                    "Content-Type": "application/json",
                },
            )
            with urlopen(req, timeout=10) as response:
                assert response.status == 200

        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(increment, range(12)))
        assert page.request.get(base + "/api/me/water/").json()["amount_ml"] == 3000
        assert not failures, failures
        print(
            "Six widths, isolation, 12 concurrent increments and console checks passed"
        )
    except Exception:
        print(page.url, failures)
        page.screenshot(path=str(evidence / "failure.png"))
        raise
    finally:
        browser.close()


if __name__ == "__main__":
    import socket

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 8000))
    with MongoClient(uri) as client, (evidence / "server.log").open("w") as log:
        if name in client.list_database_names():
            raise RuntimeError("Expected a fresh database")
        try:
            start()
            with sync_playwright() as p:
                journey(p)
        finally:
            stop()
            client.drop_database(name)
