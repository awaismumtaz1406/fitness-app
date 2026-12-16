# API

Use the Django session cookie and X-CSRFToken header for writes. Send JSON with Content-Type application/json. Ownership always comes from the session. IDs in URLs are 24-character MongoDB ObjectId strings. Anonymous DRF requests return 403. Missing and foreign records return 404. Validation returns 400. Creates return 201, deletes 204 and reads and updates 200.

Path below /api/me/ | Methods | Contract
---|---|---
profile/ | GET PATCH | full_name, age, gender (male or female), weight_kg, height_cm, goal_weight_kg, activity, goal, water_target_ml
preview/ | POST | Validate and calculate without saving
measurements/ | GET POST | weight_kg, requires completed profile
measurements/{id}/ | GET PATCH DELETE | Correct weight or remove a measurement
workouts/ | GET POST | Session and exercises array
workouts/{id}/ | GET PATCH DELETE | Supplied exercises replace the session rows
nutrition/ | GET POST | meal_name, meal_type, calories, optional protein_g, carbs_g, fats_g, serving_size, notes, date_logged
nutrition/{id}/ | GET PATCH DELETE | One meal
water/ | GET | date, amount_ml, target_ml, percent
water/increment/, water/decrement/ | POST | Optional amount_ml, default 250, range 1–5000
water/reset/ | POST | Empty object, affects today only
dashboard/ | GET | Profile, food intake, burn, net, remaining budget, hydration and training summary
progress/ | GET | Daily data, measurements, frequency, gram distribution, strength series and training summary
context/ | GET | Legacy rolling seven days, up to five sessions, plus available targets and totals

Collection lists return results, page and more, 15 per page. Use page, start and end with inclusive YYYY-MM-DD dates. Use q plus category for workouts or meal_type for food. Chart windows use days=7, 30 or 90 or start and end up to 366 days. Lifetime and current-week summary fields retain their own periods.

Profile activity codes are Sedentary, Light, Moderate, Very active and Athlete. Goals are maintain, bulk and cut. Meal types are Breakfast, Lunch, Dinner and Snack. Workout categories are Strength, Cardio, Flexibility, HIIT and Bodyweight. Example session

```json
{"title":"Upper body","duration_mins":30,"category":"Strength","calories_burned":120,"exercises":[{"group":"Chest","exercise":"Press","sets":3,"reps":8,"weight_kg":40,"rest_seconds":90,"rpe":7}]}
```

Use up to 20 rows, repeating a movement for differing loads. Optional date_logged defaults to today. Optional notes apply to the session.

POST /ai/api/chat/ takes message of 1–1000 characters and consent=true. The provider receives the last five sessions regardless of age. The response contains success, reply and ai_available. Missing consent returns 403, throttling 429 and missing configuration or provider errors 503. GET /health/ checks MongoDB without revealing configuration.
