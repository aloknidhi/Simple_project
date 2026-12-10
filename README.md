# Simple Project

A simple tracker application to learn the fundamentals of Python and AI/ML concepts.

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.12 + FastAPI |
| Frontend | React + TypeScript + Tailwind CSS (Vite) |
| Database | PostgreSQL 15 + pgvector |
| Cache | Redis |
| Auth | JWT (OAuth2) |
| Deployment | Docker + Docker Compose |

## Project Structure

```
Simple_project/
├── backend/        # FastAPI application (implemented + tested)
├── frontend/       # React + Vite frontend (scaffold to be added)
├── database/       # SQL schema and migrations
├── docs/           # Documentation
├── docker-compose.yml
└── README.md
```

## ✅ Current Status

- **Backend** — implemented: FastAPI app under `backend/` with the full `/api/v1` contract from `docs/API.md` (auth, sources, conversations, knowledge, plans, activities, analytics), SQLAlchemy models matching `database/init.sql`, JWT auth, and a passing test suite (`python3 -m unittest backend.test_main` → 9/9).
- **Frontend** — not yet implemented (React + TypeScript + Tailwind scaffold to be added; see `docs/ARCHITECTURE.md`).
- **Database** — full PostgreSQL + pgvector schema in `database/init.sql`; backend runs on SQLite locally for development and targets PostgreSQL via `DATABASE_URL` in production.

## 🛠️ Getting Started

### Prerequisites

- Python 3.12+
- Node.js 18+
- Docker & Docker Compose

### Run backend locally

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run tests
python3 -m unittest backend.test_main

# Start the API server
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

### Setup frontend (placeholder — React scaffold to be added)

```bash
cd frontend
npm install
npm run dev
```

### Run all services with Docker

```bash
docker-compose up
```

Services:

- Backend API: http://localhost:8000
- Frontend: http://localhost:3000
- Interactive API docs: http://localhost:8000/docs
- pgAdmin: http://localhost:5050

## Core API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /health | Health check |
| POST | /api/v1/auth/register | Register a new user |
| POST | /api/v1/auth/login | Login and receive a JWT token |
| GET | /api/v1/auth/me | Get current user profile |

## License

MIT
