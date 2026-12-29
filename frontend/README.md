# AutoML Ops — frontend

Next.js (App Router), TypeScript and Tailwind CSS.

```bash
npm install
cp .env.example .env.local   # optional: defaults to http://localhost:8000
npm run dev                  # http://localhost:3000
```

The backend must be running for data to load (see the main README). It allows
requests from `http://localhost:3000` by default (`AUTOML_CORS_ORIGINS`).

- `src/lib/api.ts` — typed client for every backend endpoint
- `src/components/` — shared UI
- `src/app/` — pages

Checks run in CI:

```bash
npm run lint
npm run typecheck
npm test
npm run build
```
