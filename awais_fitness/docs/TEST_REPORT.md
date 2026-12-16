# Verification on 16 December 2026

Windows, Python 3.12.16, Django 5.2.20, Node 24.14.1, Chrome, Playwright 1.66.0, MongoDB 8.2.7. The existing Python 3.11 environment and private .env were preserved. Bootstrap completed, including npm ci, the Tailwind build, pip check, Django checks, collectstatic and tests. Ruff passed. The frontend toolchain reported an outdated Browserslist dataset.

## Automated checks

18 tests passed, zero failures and zero skips. Coverage measured 836 of 896 executable statements under apps, or 93%. This excludes configuration, templates, JavaScript and browser automation. The original nine tests are retained. Tests exercise registration validation, password changes, recovery token reuse, revocation, throttling, CSRF, ID ownership, profile metrics, weight corrections, grouped and backdated workouts, PRs, date filtering, food and hydration calculations, chart windows and consent. Gemini was mocked. No actual model requests were made.

## Real database and browser

The application database awais_fitness answered ping with ok 1.0. Browser tests used a separate random awais_e2e_ database on the loopback service. Registration, logout, login, profile preview, measurement addition, two increasing loads, New PR, editing duration, deleting the baseline, breakfast, lunch, daily totals, editing and deleting a meal, 250 → 500 → 250 ml, net calories, six chart canvases and missing-key handling passed. Login and a Django process restart retained records. A second user could not read the other user's workout or meal. Twelve concurrent HTTP increments for that user produced exactly 3000 ml.

The final run passed horizontal overflow checks at 320, 375, 768, 1024, 1366 and 1920 px on landing, login, signup, recovery, dashboard, workouts, profile, nutrition, water, progress, coach, settings and password pages. No unexpected HTTP errors, failed requests or console errors were recorded. Locally generated dashboard screenshots are in evidence/. Only headless desktop Chrome with simulated widths was exercised. Midnight rollover uses a controlled clock in tests.

## Release boundaries

Compose configuration parsed successfully. The Docker Desktop engine was unavailable so container startup was not tested. With DEBUG=False, manage.py check --deploy reported security.W005 and security.W021. Verify all subdomains support HTTPS before enabling HSTS subdomains and assessing preload. SMTP delivery, live Gemini responses, backup restoration and production deployment were not exercised.
