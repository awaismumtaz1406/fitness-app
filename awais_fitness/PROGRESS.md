# Delivery checkpoints
ID | Requirement | Status | Files | Verification | Remaining
---|---|---|---|---|---
00 | Audit | [x] | Existing tree at bf1f20d | origin matched, MongoDB 8.2.7 ping on awais_fitness | Preserve three unstaged root deletions
01 | Runtime | [x] | config, bootstrap, requirements, accounts/sessions | Python 3.12 installed alongside 3.11 | npm ci/build, pip check and original suite passed
02 | FR-1 | [x] | accounts, dashboard | Recovery, login, isolation, measurements, browser | SMTP delivery external
03 | FR-2 | [x] | workouts, templates | Browser CRUD, PR and history tests | Scale testing pending
04 | FR-3 | [x] | nutrition, app.js | Meal CRUD, rollover and 12 concurrent writes | None observed
05 | FR-4 | [x] | dashboard, app.js | Chart totals and six widths | None observed
06 | Coach | [~] | ai_coach | Mock success, consent, errors and unavailable UI | Live provider needs an explicit model and credentials
07 | Release | [ ] | CI, docs | Pending | Browser and remote checks
