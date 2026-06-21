# ExpenseAI

An AI-powered expense management platform: track expenses, manage monthly budgets, automate recurring bills, explore spending analytics, and predict next month's spending with machine learning.

**Stack:** FastAPI · SQLAlchemy · SQLite · Scikit-Learn · APScheduler (backend) — Bootstrap 5 · Vanilla JS · Chart.js (frontend)

---

## 1. Project Structure

```
expense-ai/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app, CORS, scheduler lifespan
│   │   ├── database.py              # SQLAlchemy engine/session
│   │   ├── models.py                # Expense, Budget, RecurringExpense, ModelMetadata
│   │   ├── schemas.py               # Pydantic request/response models
│   │   ├── crud.py                  # DB access layer
│   │   ├── routes/
│   │   │   ├── expenses.py
│   │   │   ├── budgets.py
│   │   │   ├── recurring.py
│   │   │   ├── analytics.py
│   │   │   ├── ml.py
│   │   │   ├── export.py
│   │   │   └── dashboard.py         # aggregated dashboard summary
│   │   ├── scheduler/
│   │   │   └── recurring_jobs.py    # APScheduler daily job
│   │   └── ml/
│   │       ├── train.py
│   │       ├── predict.py
│   │       └── model.pkl            # generated after first /ml/train call
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── css/style.css
│   └── js/
│       ├── api.js                   # central API client
│       ├── app.js                   # routing, theme toggle
│       ├── dashboard.js
│       ├── expenses.js
│       ├── budget.js
│       ├── recurring.js
│       └── analytics.js             # charts + predictions page
└── README.md
```

---

## 2. Running Locally

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API runs at `http://localhost:8000`. Interactive docs (Swagger UI) are available at `http://localhost:8000/docs`; ReDoc at `http://localhost:8000/redoc`. A SQLite file `expense_ai.db` is created automatically on first run.

The recurring-expense scheduler starts automatically with the app (daily at 00:05) and also runs once immediately on startup to catch anything missed while the server was down.

### Frontend

The frontend is static HTML/CSS/JS — no build step. Serve it with any static file server:

```bash
cd frontend
python -m http.server 8080
```

Open `http://localhost:8080`. By default it talks to the backend at `http://localhost:8000`. To point at a different backend URL (e.g. after deployment), edit the line near the top of `index.html`:

```html
<script>
  window.EXPENSE_AI_API_BASE = "https://your-backend.onrender.com";
</script>
```

---

## 3. Database Schema

### `expenses`
| Column | Type | Notes |
|---|---|---|
| id | int, PK | |
| title | string | required |
| amount | float | must be > 0 |
| category | string | indexed |
| date | date | indexed |
| payment_method | string | Cash / UPI / Card / Bank Transfer |
| notes | string | optional |
| created_at / updated_at | datetime | auto-managed |

### `budgets`
| Column | Type | Notes |
|---|---|---|
| id | int, PK | |
| month | int | 1–12 |
| year | int | |
| budget_amount | float | must be > 0 |
| spent_amount | float | auto-calculated from expenses |
| remaining_amount | float | `budget_amount - spent_amount` |
| warning_threshold | float | percent, default 75 |

One budget per `(month, year)` — enforced with a unique constraint. `spent_amount`/`remaining_amount` are recalculated automatically whenever an expense in that month is created, edited, or deleted.

### `recurring_expenses`
| Column | Type | Notes |
|---|---|---|
| id | int, PK | |
| title, amount, category | — | |
| frequency | string | daily / weekly / monthly / quarterly / yearly |
| next_due_date | date | advanced automatically after generation |
| auto_generate | bool | whether the scheduler should create expenses for it |
| active | bool | pause/resume toggle |

### `model_metadata`
| Column | Type | Notes |
|---|---|---|
| id | int, PK | |
| model_type | string | linear_regression / random_forest |
| trained_at | datetime | |
| training_samples | int | months of history used |
| r2_score, mae | float | nullable, only when a held-out test set exists |
| confidence_score | float | |
| model_path | string | path to the saved `model.pkl` |

---

## 4. Budget Logic

```
remaining_budget         = budget_amount - spent_amount
budget_usage_percentage  = (spent_amount / budget_amount) * 100
```

**Status colors / alert thresholds:**

| Usage | Color | Meaning |
|---|---|---|
| < 50% | Green | On track |
| 50–75% | Yellow | 50% used alert |
| 75–90% | Orange | 75% used alert |
| ≥ 90% | Red | 90% used / budget exceeded alert |

---

## 5. Machine Learning Prediction

`POST /ml/train` aggregates historical expenses into **monthly** feature rows:

`month_index, transaction_count, average_transaction, highest_transaction → total_expenses`

- Requires **at least 2 months** of expense history.
- With 4+ months of data, the pipeline holds out a test split and reports `r2_score` / `mae`.
- Choose the algorithm with `?model_type=linear_regression` (default) or `?model_type=random_forest`.
- The fitted model is persisted to `app/ml/model.pkl` via `joblib`.

`GET /ml/predict` loads the saved model and predicts next month's total spend, returning a confidence score (0–1) and, if a budget exists for next month, a plain-language **projected budget status** ("Expected to remain within budget." / "Expected to exceed budget."). If no model has been trained yet, it falls back to a 3-month moving average with a lower confidence score so the endpoint never fails.

---

## 6. API Reference

Base URL: `http://localhost:8000`

### Expenses
| Method | Path | Description |
|---|---|---|
| POST | `/expenses` | Create expense |
| GET | `/expenses` | List with filters: `category, start_date, end_date, min_amount, max_amount, payment_method, search, sort_by, sort_order` |
| GET | `/expenses/{id}` | Get one |
| PUT | `/expenses/{id}` | Update |
| DELETE | `/expenses/{id}` | Delete |

### Budgets
| Method | Path | Description |
|---|---|---|
| POST | `/budgets` | Create (one per month/year) |
| GET | `/budgets` | List, newest first |
| GET | `/budgets/{id}` | Get one |
| PUT | `/budgets/{id}` | Update amount/threshold |
| DELETE | `/budgets/{id}` | Delete |

### Recurring
| Method | Path | Description |
|---|---|---|
| POST | `/recurring` | Create template |
| GET | `/recurring?active_only=` | List |
| GET | `/recurring/upcoming?days=7` | Due within N days |
| PUT | `/recurring/{id}` | Update |
| PUT | `/recurring/{id}/pause` | Pause |
| PUT | `/recurring/{id}/resume` | Resume |
| DELETE | `/recurring/{id}` | Delete |

### Analytics
| Method | Path |
|---|---|
| GET | `/analytics/category` |
| GET | `/analytics/monthly` |
| GET | `/analytics/payment-method` |

### Machine Learning
| Method | Path |
|---|---|
| POST | `/ml/train?model_type=linear_regression\|random_forest` |
| GET | `/ml/predict` |

### Export
| Method | Path |
|---|---|
| GET | `/export/csv` |
| GET | `/export/json` |

### Dashboard
| Method | Path | Description |
|---|---|---|
| GET | `/dashboard/summary` | Totals, current-month spend, budget status, highest expense, upcoming recurring, ML prediction — everything the Dashboard page needs in one call |

---

## 7. Deployment Guide

### Backend → Render / Railway
1. Push the `backend/` folder to a Git repository.
2. Create a new Web Service, set the root directory to `backend/`.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. SQLite is file-based; on most PaaS the filesystem is ephemeral on redeploy. For production durability, attach a persistent disk/volume to `backend/` or swap `database.py`'s `SQLALCHEMY_DATABASE_URL` for a managed Postgres URL (the SQLAlchemy models work unchanged with Postgres).

### Frontend → Vercel / Netlify / GitHub Pages
1. Push the `frontend/` folder to a Git repository (or a `frontend` subfolder of the same repo).
2. Deploy as a static site — no build command needed.
3. Set `window.EXPENSE_AI_API_BASE` in `index.html` to your deployed backend URL before deploying.
4. Ensure the backend's CORS settings (in `main.py`) allow your frontend's origin — the default config allows `*` for convenience; restrict it for production.

---

## 8. Validation Rules

- `amount` and `budget_amount` must be greater than 0 (enforced by Pydantic `gt=0`).
- `payment_method` is restricted to `Cash | UPI | Card | Bank Transfer`.
- `frequency` is restricted to `daily | weekly | monthly | quarterly | yearly`.
- `warning_threshold` is constrained to 1–100.
- One budget per month/year is enforced at the database level.
- Required fields (`title`, `category`, `date`, etc.) are enforced by Pydantic; omitting them returns `422 Unprocessable Entity` with details.

---

## 9. Notes on the ML Pipeline Files

- `app/ml/train.py` — `build_monthly_features()` aggregates raw expenses into monthly rows; `train_model()` fits and persists the model.
- `app/ml/predict.py` — `predict_next_month()` loads `model.pkl` and produces the next month's forecast plus a confidence score; falls back to a moving average if no model exists yet.
- `app/ml/model.pkl` is created the first time you call `POST /ml/train` — it is not checked into the repo by default (see `.gitignore` recommendation below).

**Recommended `.gitignore` additions:**
```
backend/expense_ai.db
backend/app/ml/model.pkl
backend/venv/
__pycache__/
```
