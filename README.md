# Udaan Backend

FastAPI + MongoDB Atlas backend for the Udaan SIH prototype.

## Features
- Unique email + username signup
- 4-step profile data support
- Demo OTP send/verify endpoints (set `OTP_DEBUG=false` when a real SMS provider is connected)
- JWT login/session
- MongoDB Atlas profile persistence
- Profile completion calculation; business step can be skipped and remains incomplete
- Scheme recommendation ranking and dashboard summary
- GitHub Pages / local CORS configuration

## Local run
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

## Render
Build command:
```bash
pip install -r requirements.txt
```
Start command:
```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Environment variables:
- `MONGODB_URI`
- `MONGODB_DB=udaan`
- `JWT_SECRET`
- `ACCESS_TOKEN_MINUTES=10080`
- `FRONTEND_ORIGINS=https://surajkr12444-prog.github.io`
- `PYTHON_VERSION=3.13.5`
- `OTP_DEBUG=true` for SIH demo OTP display
