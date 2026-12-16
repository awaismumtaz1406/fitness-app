# Architecture and operations

Django routes HTML and DRF requests through the same session identity. An in-memory Django User represents the MongoEngine account for password validation and session hashing. No SQL backend persists it. Login rotates session keys. Logout deletes the server record. Password change rotates the current session and invalidates other session hashes. The backend ignores client ownership claims. Writes use CSRF verification.

## Collections

Collection | Purpose and relevant indexes
---|---
users | Integer sequence IDs, unique lowercase username and email, Django password hashes
user_profiles | Unique user_id, targets dictionary, creation and update timestamps
weight_logs | user_id and descending recorded_at, historical BMI and profile snapshot
workout_logs | user_id and descending date, additional category/date and normalized movement/date indexes per user
movement | Private library, unique user_id/group/name
nutrition_logs | user_id/date_logged and user_id/meal_type/date_logged
checklist | Unique user_id/day/goal, independent of actual consumption
water_logs | Unique user_id/date with an atomic aggregation update per Karachi calendar day
sessions, limits | Random session keys and hashed rate buckets with expiration indexes

Existing integer ownership, collection names, embedded exercises, date and duration_mins remain compatible. New fields have defaults. No destructive migration or conversion is needed. Workout splits and meal budgets are generated from code. No persistent chat, workout plan or meal plan collections are needed.

## Semantics and limits

Dates use Asia/Karachi, weeks start Monday. A session contributes duration and exercise calories once. Same-session rows share one peak per normalized movement. Chronological records use date and ID as the tie-breaker. The first observed load is a baseline. Record calculations stream projected workouts so edits and backdating are immediately reflected. This remains linear in lifetime sessions. Benchmark larger accounts before scaling. Charts query bounded periods and represent missing weight and water with null. The final daily weight is plotted.

Adult BMI and Mifflin-St Jeor calculations are estimates. Activity factors range from 1.2 to 1.9. Maintenance uses estimated TDEE and the gain and loss adjustments are +10% and −10%. Food budget excludes exercise credits. The optional macros on food records are user inputs. Missing values contribute no grams. No verified food database is connected.

## Production checklist

Use DEBUG=False, explicit ALLOWED_HOSTS, a unique secret, an authenticated private MongoDB connection and TLS. Disable unauthenticated database access. Use a TLS-aware gateway with trusted scheme and client address handling. Strip untrusted forwarding headers. Review the IP rate limits when deploying behind a proxy. Login allows ten requests per five-minute IP window. Recovery allows five and chat allows ten per account. Keep reset URLs and request bodies out of access logs. Use SMTP and test delivery. Run collectstatic and manage.py check --deploy. The container runs Gunicorn with WhiteNoise. Review retention, consent, health data access, monitoring and backup restore drills before public launch.

## Backup and recovery

Use MongoDB Database Tools from a trusted host. Quiesce writes for a consistent standalone backup. Restrict access and encrypt backups. For default local development use a fresh archive path and an unused restore database.

```powershell
$stamp = Get-Date -Format yyyyMMddHHmmss
$archive = Join-Path $env:USERPROFILE "fitness-$stamp.archive.gz"
mongodump --db awais_fitness --gzip --archive="$archive"
mongorestore --gzip --archive="$archive" --nsInclude="awais_fitness.*" --nsFrom="awais_fitness.*" --nsTo="fitness_restore_$stamp.*"
```

Use credential prompts or secured configuration for authenticated hosts. Verify record counts, indexes and sample profiles in isolation. Keep outbound services disabled. Expire restored sessions before a controlled cutover. Retain the previous database for rollback. Never restore over the live collection or use --drop against it.
