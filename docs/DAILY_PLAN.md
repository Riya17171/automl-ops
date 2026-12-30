# Daily Commit Plan — 2026-12-21 to 2027-02-28

One meaningful commit every day for 70 days. Each line is the commit message to use and the work behind it. Tick the box when it is pushed.

`scripts/commit-reminder.sh` reads this file, so keep each day on one line in the form `- [ ] **YYYY-MM-DD** \`commit message\` — details`.

If a day's work runs long, commit the part that works and move the rest to the next day. Never commit broken code just to keep the streak.

## Milestone 1 — Project Foundation (Dec 21 – Dec 30)

- [x] **2026-12-21** `chore: initialize AutoML Ops repository` — README, project brief, this plan, FastAPI skeleton with /health and its test, commit reminder script
- [x] **2026-12-22** `feat(backend): add settings and structured logging` — pydantic-settings config, .env.example, JSON logging, app factory
- [x] **2026-12-23** `feat(db): set up PostgreSQL with SQLAlchemy and Alembic` — engine/session, first migration with a datasets table
- [x] **2026-12-24** `feat(api): add dataset upload endpoint` — CSV/Parquet upload, size and type limits, file stored on disk, metadata row in DB
- [ ] **2026-12-25** ~~`feat(api): list, get, delete and preview datasets`~~ — missed; built on Dec 26 together with its tests
- [x] **2026-12-26** `feat(api): list, get, delete and preview datasets` — paginated list, first-N-rows preview (CSV and Parquet via Polars), tests for every dataset endpoint against a throwaway test database (Dec 25 + Dec 26 work)
- [x] **2026-12-27** `ci: run ruff and pytest on GitHub Actions` — workflow on push and pull request, Postgres service container (light day)
- [x] **2026-12-28** `feat(frontend): scaffold Next.js app with Tailwind` — frontend/ with TypeScript, layout, navigation, API client
- [x] **2026-12-29** `feat(frontend): dataset upload page` — drag-and-drop, progress, error states, wired to the API
- [x] **2026-12-30** `docs: add local development guide` — docs/LOCAL_DEV.md (the list and preview pages moved to Dec 31)

## Milestone 2 — Intelligent Data Processing (Dec 31 – Jan 10)

- [ ] **2026-12-31** `feat(frontend): datasets list and preview pages` — table preview; Milestone 1 done; column type inference moves into Jan 1
- [ ] **2027-01-01** `feat(profiling): infer column types` + per-column statistics — numeric, categorical, datetime, text and ID-like detection with Polars
- [ ] ~~2027-01-01~~ `feat(profiling): compute per-column statistics` — missing %, cardinality, distributions, top values, stored as a JSON profile
- [ ] **2027-01-02** `feat(api): expose dataset profile endpoint` — /datasets/{id}/profile, profile cached in the database
- [ ] **2027-01-03** `feat(eda): add correlations and target analysis` — correlation matrix, feature-vs-target relationships, class balance
- [ ] **2027-01-04** `feat(quality): detect data quality issues` — duplicates, constant columns, high-missing columns, IQR outliers
- [ ] **2027-01-05** `feat(frontend): dataset profile page` — per-column cards and quality warnings
- [ ] **2027-01-06** `feat(preprocess): missing value strategies` — median, mode and missing-indicator transformers
- [ ] **2027-01-07** `feat(preprocess): build ColumnTransformer from profile` — one-hot vs target encoding by cardinality, scaling
- [ ] **2027-01-08** `feat(validation): generate Great Expectations suites` — suite built from the profile, validate new batches against it
- [ ] **2027-01-09** `feat(leakage): detect data leakage` — near-perfect target correlation, ID-like columns, train/test row overlap
- [ ] **2027-01-10** `test(data): fixtures for profiling and preprocessing` — classification and regression sample datasets; Milestone 2 done

## Milestone 3 — Automated ML Engine (Jan 11 – Jan 22)

- [ ] **2027-01-11** `feat(automl): detect problem type` — binary, multiclass or regression from the target column
- [ ] **2027-01-12** `feat(automl): split strategy with locked holdout` — stratified or time-based split, holdout never seen during tuning
- [ ] **2027-01-13** `feat(automl): baseline models with cross-validation` — dummy and linear/logistic baselines
- [ ] **2027-01-14** `feat(automl): add model zoo` — RandomForest, XGBoost, LightGBM behind one interface
- [ ] **2027-01-15** `feat(automl): objective-aware metric registry` — accuracy, F1, ROC-AUC, PR-AUC, recall, RMSE, MAE, R²
- [ ] **2027-01-16** `feat(hpo): Optuna search spaces and budgets` — per-model spaces, trial and time limits
- [ ] **2027-01-17** `feat(hpo): pruning and reproducible seeds` — median pruner, early stopping, fixed seeds
- [ ] **2027-01-18** `feat(tracking): log runs to MLflow` — params, metrics and artifacts for every trial
- [ ] **2027-01-19** `feat(jobs): run training on Celery workers` — Redis broker, job status endpoint
- [ ] **2027-01-20** `feat(automl): leaderboard and ensembles` — ranked candidates, voting/stacking of the top models
- [ ] **2027-01-21** `feat(frontend): experiment page` — start a run, live status, leaderboard
- [ ] **2027-01-22** `test(automl): end-to-end run and baseline benchmark` — upload → profile → train → leaderboard; results on 3 public datasets in docs; Milestone 3 done

## Milestone 4 — Multi-Agent Intelligence (Jan 23 – Feb 3)

- [ ] **2027-01-23** `feat(agents): LangGraph state and graph skeleton` — shared state: objective, dataset, profile, plan, artifacts, log
- [ ] **2027-01-24** `feat(agents): LLM client with structured output` — OpenAI wrapper, retries, token accounting
- [ ] **2027-01-25** `feat(agents): orchestrator parses objectives` — natural language → task spec (target, problem type, metric, constraints)
- [ ] **2027-01-26** `feat(agents): data analyst agent` — calls profiling and quality tools, writes findings
- [ ] **2027-01-27** `feat(agents): data and feature engineering agents` — choose preprocessing and features through tools
- [ ] **2027-01-28** `feat(agents): research and training agents` — pick candidate models and HPO budget, launch training
- [ ] **2027-01-29** `feat(agents): evaluation agent` — checks result against the objective, overfitting check, pass/fail gate
- [ ] **2027-01-30** `feat(agents): debugging agent with bounded retries` — diagnose tool failures and retry with a fix
- [ ] **2027-01-31** `feat(agents): persist decision log` — every decision stored with its rationale, readable through the API
- [ ] **2027-02-01** `feat(frontend): objective input and live agent timeline` — server-sent events stream of agent steps
- [ ] **2027-02-02** `feat(explain): SHAP explanations and model report` — global and per-prediction SHAP; documentation agent writes a model card
- [ ] **2027-02-03** `test(agents): graph tests with a mocked LLM` — golden-path churn run; Milestone 4 done

## Milestone 5 — Production MLOps (Feb 4 – Feb 12)

Install Docker Desktop before Feb 8.

- [ ] **2027-02-04** `feat(registry): MLflow model registry` — register, version and stage models
- [ ] **2027-02-05** `feat(registry): dataset versioning and lineage` — content hash per dataset, data version linked to model version
- [ ] **2027-02-06** `feat(approval): human approval gate` — approve/reject endpoint, only approved models can deploy
- [ ] **2027-02-07** `feat(serving): prediction service` — loads a registered model, /predict with input schema validation
- [ ] **2027-02-08** `build: Dockerfiles and docker-compose` — api, worker, serving, Postgres, Redis, MLflow
- [ ] **2027-02-09** `feat(deploy): deployment agent` — builds and starts the serving container for an approved version
- [ ] **2027-02-10** `feat(deploy): rollback to previous version` — one call restores the last production model
- [ ] **2027-02-11** `ci: build images and run integration tests` — compose stack in GitHub Actions
- [ ] **2027-02-12** `feat(frontend): models page` — versions, approve, deploy, rollback; Milestone 5 done

## Milestone 6 — Autonomous Monitoring (Feb 13 – Feb 21)

- [ ] **2027-02-13** `feat(monitoring): log predictions` — inputs and outputs stored per model version
- [ ] **2027-02-14** `feat(monitoring): data drift with Evidently` — drift report against the training reference
- [ ] **2027-02-15** `feat(monitoring): prediction drift and label feedback` — feedback endpoint, live metrics when labels arrive
- [ ] **2027-02-16** `feat(monitoring): scheduled drift checks and alerts` — Celery beat job, thresholds
- [ ] **2027-02-17** `feat(metrics): Prometheus metrics and Grafana dashboard` — latency, request count, drift score
- [ ] **2027-02-18** `feat(agents): monitoring agent root-cause analysis` — which features moved and by how much
- [ ] **2027-02-19** `feat(retrain): retraining pipeline` — triggered by drift, trains a challenger on new data
- [ ] **2027-02-20** `feat(retrain): champion/challenger validation gate` — challenger must beat the champion on holdout before approval
- [ ] **2027-02-21** `feat(frontend): monitoring dashboard` — drift simulation test; Milestone 6 done

## Milestone 7 — Production Readiness (Feb 22 – Feb 28)

- [ ] **2027-02-22** `feat(auth): accounts and JWT auth` — users own their datasets and runs
- [ ] **2027-02-23** `feat(security): sandbox agent-executed code` — subprocess with CPU, memory and time limits, no network
- [ ] **2027-02-24** `feat(limits): token budgets and cost tracking` — per-run budget with a hard stop
- [ ] **2027-02-25** `test: raise coverage and load-test predictions` — unit and integration gaps, /predict load test
- [ ] **2027-02-26** `perf: benchmark report` — AutoML Ops vs baselines on public datasets, numbers in docs
- [ ] **2027-02-27** `docs: architecture, API and agent design` — diagrams and screenshots
- [ ] **2027-02-28** `release: v1.0.0` — tag, CHANGELOG, demo GIF in README

## After February

- Kubernetes deployment (advanced milestone)
- PyTorch models for text and image data
