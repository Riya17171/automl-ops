# AutoML Ops — Autonomous ML Engineer

[![CI](https://github.com/Riya17171/automl-ops/actions/workflows/ci.yml/badge.svg)](https://github.com/Riya17171/automl-ops/actions/workflows/ci.yml)

An agentic platform that turns a raw dataset and a plain-English objective into an evaluated, deployable and monitored machine learning model.

> "Predict customer churn while minimizing false negatives."

From an objective like this, a team of specialised agents profiles the data, cleans it, engineers features, trains and tunes candidate models, explains the winner, deploys it behind an API after human approval, and watches it for drift.

**Status:** Milestone 1 — project foundation (started 2026-12-21). Progress is tracked one commit per day in [`docs/DAILY_PLAN.md`](docs/DAILY_PLAN.md).

## How it works

```
Objective (natural language)
  → Orchestrator agent plans the run
  → Data analysis + validation
  → Feature engineering
  → Model training + hyperparameter optimisation
  → Evaluation + explainability
  → Model registry
  → Human approval
  → Deployment (REST API)
  → Continuous monitoring
  → Retraining + re-evaluation (gated)
```

## Agents

| Agent | Responsibility |
|---|---|
| Orchestrator | Plans and coordinates the workflow |
| Data Analyst | EDA and data quality issues |
| Data Engineering | Cleaning, transformation, validation |
| Feature Engineering | Creates and selects features |
| ML Research | Recommends algorithms |
| Training | Trains and tunes candidates |
| Evaluation | Accuracy, bias, generalisation |
| Debugging | Diagnoses pipeline failures |
| Deployment | Packages and deploys approved models |
| Monitoring | Drift and performance degradation |
| Documentation | Reports and model cards |

## Stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy, PostgreSQL, Celery + Redis
- **Agents:** LangGraph, OpenAI API
- **ML:** scikit-learn, XGBoost, LightGBM, Optuna, SHAP
- **Data:** Pandas, Polars, Great Expectations
- **MLOps:** MLflow (tracking + registry), Evidently (drift), Docker, GitHub Actions, Prometheus + Grafana
- **Frontend:** Next.js, TypeScript, Tailwind CSS

## Repository layout

```
backend/    FastAPI service, ML engine and agents
docs/       Project brief, daily plan, design notes
scripts/    Developer tooling
frontend/   Next.js app (see frontend/README.md)
```

## Run the backend

Requires [uv](https://docs.astral.sh/uv/) and a running PostgreSQL server.

```bash
cd backend
cp .env.example .env                    # optional: every setting has a default
uv sync
createdb automl                         # once
uv run alembic upgrade head             # create or update the tables
uv run uvicorn app.main:app --reload   # http://localhost:8000/docs
uv run pytest
```

Settings come from `AUTOML_*` environment variables or `backend/.env` (see [`backend/.env.example`](backend/.env.example)). Logs are JSON by default (`AUTOML_LOG_FORMAT=console` for readable local logs), and every request gets an `X-Request-ID` that appears in its log lines.

The database defaults to `automl` on `localhost:5432`; set `AUTOML_DATABASE_URL` to use another one. After changing a model in `app/models/`, generate a migration with `uv run alembic revision --autogenerate -m "describe the change"` and review it before committing. Database tests create and drop their own temporary database, and are skipped if PostgreSQL is not reachable.

### Upload a dataset

```bash
curl -F file=@churn.csv -F name="Customer churn" http://localhost:8000/datasets
```

`POST /datasets` accepts `.csv` and `.parquet` files up to 100 MB (`AUTOML_MAX_UPLOAD_BYTES`). Files are stored under `backend/storage/` (`AUTOML_STORAGE_DIR`), and their metadata in the `datasets` table.

## Roadmap

1. Project foundation — API, database, dataset upload, frontend shell
2. Intelligent data processing — profiling, EDA, preprocessing, validation, leakage checks
3. Automated ML engine — problem detection, model zoo, cross-validation, Optuna, MLflow
4. Multi-agent intelligence — LangGraph agents, objective parsing, error recovery, SHAP reports
5. Production MLOps — registry, versioning, approval gate, Docker serving, rollback
6. Autonomous monitoring — drift detection, alerts, root-cause analysis, gated retraining
7. Production readiness — auth, sandboxing, token limits, tests, benchmarks, docs

Local setup: [`docs/LOCAL_DEV.md`](docs/LOCAL_DEV.md). Full specification: [`docs/PROJECT_BRIEF.md`](docs/PROJECT_BRIEF.md).
