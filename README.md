# Udaan Backend

FastAPI + MongoDB Atlas backend for Udaan authentication and saved match-profile completion.

## Features

- User signup and login
- JWT authentication
- MongoDB Atlas persistence
- Profile autosave
- Profile completion percentage (5 matching sections = 20% each)
- CORS support for local development and GitHub Pages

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

## Required environment variables

```text
MONGODB_URI=mongodb+srv://...
MONGODB_DB=udaan
JWT_SECRET=your-long-random-secret
FRONTEND_ORIGINS=https://surajkr12444-prog.github.io
ACCESS_TOKEN_MINUTES=10080
```

`FRONTEND_ORIGINS` accepts comma-separated origins. If a GitHub Pages path such as
`https://surajkr12444-prog.github.io/Udaan-Frontend/` is supplied, the backend automatically normalizes it to the browser origin `https://surajkr12444-prog.github.io`.

## Render Web Service

- Runtime: Python
- Recommended `PYTHON_VERSION`: `3.13.5`
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

Health check:

```text
GET /api/health
```

Expected response when MongoDB is connected:

```json
{
  "status": "ok",
  "database": "mongodb",
  "database_name": "udaan"
}
```

## API endpoints

- `POST /api/auth/signup`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `GET /api/profile`
- `PUT /api/profile`
- `GET /api/health`
