# SRS traceability

Requirement ID | Feature | Implementation | Tests | Status
---|---|---|---|---
FR-1.1 | Registration | accounts/views, models | test_account, signup in browser | Passed
FR-1.2 | Authentication | backend, sessions, recovery | test_login, test_password_change, test_account, test_api_ownership_and_csrf | Passed locally
FR-1.3 | Profile and measurements | dashboard/metrics, profile | test_profile, test_restore_target, browser | Passed
FR-2.1 | Workout logging | workouts/tracker, models | test_sessions, test_workout | Passed
FR-2.2 | History and records | workouts/services | test_sessions, test_chart_window_and_meal_dates, browser | Passed
FR-2.3 | Edit and delete | workouts/views, dashboard/views | test_edit_and_remove, test_foreign_edits, browser | Passed
FR-3.1 | Nutrition | nutrition/forms, services, views | test_nutrition, meal filters, browser | Passed
FR-3.2 | Water | nutrition/services, app.js | test_water, concurrent browser requests | Passed
FR-4.1 | Metrics | dashboard/metrics | test_metrics, test_preview, test_profile | Passed
FR-4.2 | Dashboard and progress | dashboard/services, charts, app.js | test_nutrition, test_chart_window_and_meal_dates, browser | Passed
AI | Optional coach | ai_coach services and chat template | test_coach, test_context_isolation_and_consent, browser | Live provider pending
