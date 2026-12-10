# RetailMind — Intelligent Retail Demand & Profit Prediction Platform

RetailMind is a full-stack, self-hosted retail intelligence platform designed for independent grocers, specialty markets, and multi-store retail teams. It integrates transactional POS sales, atomic inventory control, supplier purchase orders, CSV historical ingestion, local Scikit-learn demand forecasting, gross profit intelligence, smart reorder planning, What-If scenario modeling, and CSV/Excel/PDF reporting without any external or paid AI APIs.

## Key Principles

- **100% Local & Offline-Capable**: All ML models (Linear Regression, Random Forest, Gradient Boosting, HistGradientBoosting, and Random Forest Movement Classifier) train and execute locally via Scikit-learn and Joblib.
- **Database-Driven Operations**: Every KPI, chart, alert, and report is calculated directly from normalized PostgreSQL/SQLite records.
- **Accounting Transparency**: Gross Profit (`Revenue - COGS`) is strictly separated from Net Profit; RetailMind never fabricates net profit without operating expense data.
- **Time-Aware ML Evaluation**: Chronological train/test splits and `TimeSeriesSplit` validation prevent data leakage. Uncertainty bounds use empirical 10th–90th percentile out-of-sample residuals.

## Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Recharts, Lucide React, React Router, Axios
- **Backend**: Python 3.12, Django 5.1, Django REST Framework, SimpleJWT, Pandas, NumPy, Scikit-learn, Joblib, OpenPyXL, ReportLab
- **Database**: SQLite (local development default) or PostgreSQL 16 (`DB_ENGINE=postgres`)
- **Testing & Quality**: Pytest, pytest-django, Vitest, React Testing Library, Ruff, ESLint, Prettier
- **Infrastructure**: Docker, Docker Compose, GitHub Actions CI

## Quick Local Setup

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py seed_retailmind
python manage.py runserver
```

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### 3. Seeded Demo Accounts

| Role | Email | Password |
| --- | --- | --- |
| Super Admin | `admin@retailmind.local` | `RetailAdmin#2026` |
| Store Owner | `owner@retailmind.local` | `RetailOwner#2026` |
| Inventory Manager | `inventory@retailmind.local` | `RetailInv#2026` |
| Sales Analyst | `analyst@retailmind.local` | `RetailAnalyst#2026` |

## Running Automated Tests

```bash
# Backend Pytest
./backend/.venv/Scripts/python.exe -m pytest backend/tests -v

# Frontend Vitest
npm --prefix frontend run test
```

## Docker Deployment (PostgreSQL + Backend + Nginx Frontend)

```bash
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000/api/v1/health/`

## Documentation

- [Architecture Overview](docs/ARCHITECTURE.md)
- [Database ER Diagram](docs/DATABASE_ER.md)
- [ML Workflow & Forecasting Pipeline](docs/ML_WORKFLOW.md)
- [User Manual](docs/USER_MANUAL.md)
- [Development Ledger](docs/DEVELOPMENT_LEDGER.md)
