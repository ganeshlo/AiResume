# SmartHire AI — Frontend

React 18 SPA built with **Vite**, **Bootstrap 5**, **React Router v6**, and **Axios**.

## Structure
```
src/
├── api/              # Axios resource clients
├── components/       # Shared dumb UI
├── context/          # React Contexts (Auth, Toast)
├── features/         # Feature slices (auth, student, recruiter, admin)
├── hooks/
├── layouts/
├── pages/
├── routes/
├── store/
├── styles/
└── utils/
```

See `docs/02-module-structure.md` for the complete feature-sliced layout.

## Local dev
```bash
npm install
cp .env.example .env
npm run dev          # http://localhost:3000
```

## Build
```bash
npm run build        # → dist/
npm run preview      # serve dist/ locally
```

## Tests
```bash
npm test             # Vitest
npm run lint
```
