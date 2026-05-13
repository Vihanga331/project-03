# Note : This is an AI generated code. User still learning basic.
## This small project target is to gain some experience in python, backend and networking
### Email Sender App

A full-stack desktop email sender built with **Flet** (frontend) + **FastAPI** (backend).

## Quick start

### 1. Install dependencies

```bash
# Backend
cd backend
pip install fastapi uvicorn[standard] python-jose[cryptography] passlib[bcrypt] httpx python-multipart

# Frontend
cd ../frontend
pip install flet httpx
```

### 2. Configure SMTP credentials

Edit `backend/main.py` → find the `FAKE_USERS` dict and replace:
- `smtp_user` — your Gmail address
- `smtp_pass` — your **Gmail App Password** (not your account password)
  - Enable 2FA → Google Account → Security → App Passwords → generate one

### 3. Run the backend

```bash
cd backend
uvicorn main:app --reload
# API docs: http://127.0.0.1:8000/docs
```

### 4. Run the Flet app

```bash
cd frontend
python app.py
```

### Default test credentials

| Field    | Value            |
|----------|------------------|
| Email    | user@example.com |
| Password | password123      |

---

## Project structure

```
email_app/
├── backend/
│   └── main.py          ← FastAPI app (auth + email)
└── frontend/
    └── app.py           ← Flet UI (login + compose screens)
```

## API endpoints

| Method | Path           | Auth required | Description            |
|--------|----------------|--------------|------------------------|
| POST   | /auth/login    | No           | Returns JWT token       |
| GET    | /auth/me       | Yes          | Returns current user    |
| POST   | /email/send    | Yes          | Sends email via SMTP    |
| GET    | /              | No           | Health check            |

Interactive docs available at `http://127.0.0.1:8000/docs` while the server is running.
