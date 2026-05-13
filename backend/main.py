"""
Email Sender Backend — FastAPI
Handles: authentication, session management, and SMTP email dispatch.
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

# ─────────────────────────────────────────────────────────────
# App setup
# ─────────────────────────────────────────────────────────────
app = FastAPI(title="Email Sender API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # In production, restrict to your Flet app origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────────────────────
# Security config
# ─────────────────────────────────────────────────────────────
SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production-32-chars-min")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# ─────────────────────────────────────────────────────────────────────────────
# Fake user DB (replace with a real DB in production)
# ─────────────────────────────────────────────────────────────────────────────
FAKE_USERS = {
    "user@example.com": {
        "email": "user@example.com",
        "hashed_password": pwd_context.hash("password123"),
        # SMTP credentials stored per-user so each user sends from their own account
        "smtp_host": "smtp.gmail.com",
        "smtp_port": 587,
        "smtp_user": "your_gmail@gmail.com",
        "smtp_pass": "your_app_password",   # Use Gmail App Password
    }
}

# ─────────────────────────────────────────────────────────────
# Pydantic schemas
# ─────────────────────────────────────────────────────────────
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: str | None = None

class UserLogin(BaseModel):
    email: str
    password: str

class EmailPayload(BaseModel):
    to: str
    subject: str
    body: str
    is_html: bool = False

class EmailResponse(BaseModel):
    success: bool
    message: str

# ─────────────────────────────────────────────────────────────
# Auth helpers
# ─────────────────────────────────────────────────────────────
def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = TokenData(email=email)
    except JWTError:
        raise credentials_exception

    user = FAKE_USERS.get(token_data.email)
    if user is None:
        raise credentials_exception
    return user

# ─────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────

@app.post("/auth/login", response_model=Token, tags=["Auth"])
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Authenticate a user with email + password.
    Returns a JWT bearer token on success.
    username field carries the email address (OAuth2 standard).
    """
    user = FAKE_USERS.get(form_data.username)
    if not user or not verify_password(form_data.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(
        data={"sub": user["email"]},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/auth/me", tags=["Auth"])
def me(current_user: dict = Depends(get_current_user)):
    """Return the email address of the currently authenticated user."""
    return {"email": current_user["email"]}


@app.post("/email/send", response_model=EmailResponse, tags=["Email"])
def send_email(payload: EmailPayload, current_user: dict = Depends(get_current_user)):
    """
    Send an email via SMTP using the authenticated user's credentials.
    Supports plain text and HTML bodies.
    """
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = payload.subject
        msg["From"]    = current_user["smtp_user"]
        msg["To"]      = payload.to

        part = MIMEText(payload.body, "html" if payload.is_html else "plain")
        msg.attach(part)

        with smtplib.SMTP(current_user["smtp_host"], current_user["smtp_port"]) as server:
            server.ehlo()
            server.starttls()
            server.login(current_user["smtp_user"], current_user["smtp_pass"])
            server.sendmail(current_user["smtp_user"], payload.to, msg.as_string())

        return EmailResponse(success=True, message="Email sent successfully")

    except smtplib.SMTPAuthenticationError:
        raise HTTPException(status_code=502, detail="SMTP authentication failed. Check your App Password.")
    except smtplib.SMTPException as e:
        raise HTTPException(status_code=502, detail=f"SMTP error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")


@app.get("/", tags=["Health"])
def health():
    return {"status": "ok", "service": "Email Sender API"}
