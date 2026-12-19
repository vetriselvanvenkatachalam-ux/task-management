import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user
from app.core.config import settings
from app.core.rate_limit import enforce_rate_limit
from app.core.security import create_access_token
from app.database.mysql import get_db
from app.models import User, UserSession
from app.schemas.auth import AuthUser, LoginRequest, RegisterRequest
from app.services.auth import authenticate_user, register_user

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])
ACCESS_COOKIE = "taskflow_access"
REFRESH_COOKIE = "taskflow_refresh"
CSRF_COOKIE = "taskflow_csrf"

def _secure_cookie() -> bool:
    return settings.auth_cookie_secure if settings.auth_cookie_secure is not None else settings.environment.lower() in {"production", "prod"}

def _hash_refresh(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def _set_session_cookies(response: Response, access_token: str, refresh_token: str, csrf_token: str) -> None:
    secure = _secure_cookie()
    response.set_cookie(ACCESS_COOKIE, access_token, max_age=settings.access_token_expire_minutes * 60, httponly=True, secure=secure, samesite="lax", path="/api/v1")
    response.set_cookie(REFRESH_COOKIE, refresh_token, max_age=settings.refresh_token_expire_days * 86400, httponly=True, secure=secure, samesite="lax", path="/api/v1/auth")
    response.set_cookie(CSRF_COOKIE, csrf_token, max_age=settings.refresh_token_expire_days * 86400, httponly=False, secure=secure, samesite="lax", path="/")

def _clear_session_cookies(response: Response) -> None:
    secure = _secure_cookie()
    response.delete_cookie(ACCESS_COOKIE, path="/api/v1", secure=secure, httponly=True, samesite="lax")
    response.delete_cookie(REFRESH_COOKIE, path="/api/v1/auth", secure=secure, httponly=True, samesite="lax")
    response.delete_cookie(CSRF_COOKIE, path="/", secure=secure, samesite="lax")

def _require_csrf(request: Request) -> None:
    cookie = request.cookies.get(CSRF_COOKIE)
    header = request.headers.get("X-CSRF-Token")
    if not cookie or not header or not secrets.compare_digest(cookie, header):
        raise HTTPException(status_code=403, detail="CSRF validation failed")

@router.post("/register", response_model=AuthUser, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    enforce_rate_limit(f"auth:register:{client_ip}", limit=5, window_seconds=3600)
    return register_user(db, str(payload.email), payload.full_name, payload.password)

@router.post("/login", response_model=AuthUser)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    enforce_rate_limit(f"auth:login:{client_ip}", limit=10, window_seconds=60)
    token, user = authenticate_user(db, str(payload.email), payload.password)
    refresh_token = secrets.token_urlsafe(48)
    csrf_token = secrets.token_urlsafe(32)
    session = UserSession(user_id=user.id, refresh_token_hash=_hash_refresh(refresh_token), expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days))
    db.add(session); db.commit()
    _set_session_cookies(response, token, refresh_token, csrf_token)
    return user

@router.post("/refresh", response_model=AuthUser)
def refresh(request: Request, response: Response, refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE), db: Session = Depends(get_db)):
    _require_csrf(request)
    if not refresh_token:
        raise HTTPException(401, "Refresh session is missing")
    session = db.scalar(select(UserSession).where(UserSession.refresh_token_hash == _hash_refresh(refresh_token)).with_for_update())
    now = datetime.now(timezone.utc)
    if session is None or session.revoked_at is not None or session.expires_at.replace(tzinfo=timezone.utc) <= now:
        raise HTTPException(401, "Refresh session is invalid or expired")
    user = db.get(User, session.user_id)
    if user is None or not user.is_active:
        session.revoked_at = now; db.commit()
        raise HTTPException(401, "User is inactive or no longer exists")
    new_refresh = secrets.token_urlsafe(48)
    session.refresh_token_hash = _hash_refresh(new_refresh)
    session.expires_at = now + timedelta(days=settings.refresh_token_expire_days)
    db.commit()
    _set_session_cookies(response, create_access_token(user.id), new_refresh, secrets.token_urlsafe(32))
    return user

@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE), db: Session = Depends(get_db)):
    if request.cookies.get(ACCESS_COOKIE) or refresh_token:
        _require_csrf(request)
    if refresh_token:
        session = db.scalar(select(UserSession).where(UserSession.refresh_token_hash == _hash_refresh(refresh_token)).with_for_update())
        if session is not None and session.revoked_at is None:
            session.revoked_at = datetime.now(timezone.utc); db.commit()
    _clear_session_cookies(response)
    final_response = Response(status_code=status.HTTP_204_NO_CONTENT)
    final_response.raw_headers = list(response.raw_headers)
    return final_response

@router.get("/me", response_model=AuthUser)
def me(user=Depends(get_current_user)):
    return user
