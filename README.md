# Udaan.AI Backend

FastAPI backend for authentication and saved match-profile completion.

## Local run

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

API docs: `http://localhost:8000/docs`

## Render Web Service

- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

Set environment variables:
- `JWT_SECRET` = a long random secret
- `FRONTEND_ORIGINS` = your deployed frontend URL, e.g. `https://your-frontend.onrender.com`
- `DATABASE_URL` = Render PostgreSQL external/internal URL (recommended). If omitted, SQLite is used for local/demo testing only.
