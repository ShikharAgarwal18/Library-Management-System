"""
Authentication helpers for Library Management System.
Uses simple inline-callable functions instead of decorators,
so FastAPI's Depends(get_db) injection is never broken.
"""
from passlib.context import CryptContext
from fastapi import Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from models import User, UserRole

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def authenticate_user(db: Session, username: str, password: str):
    """Return User if credentials valid, else False."""
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.password_hash):
        return False
    return user


def get_current_user(request: Request, db: Session):
    """Return the logged-in User object, or None."""
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return db.query(User).filter(User.id == user_id).first()


def check_login(request: Request):
    """
    Call at the top of any route that requires login.
    Returns RedirectResponse to /login if not logged in, else None.
    Usage:
        redir = check_login(request)
        if redir: return redir
    """
    if not request.session.get("user_id"):
        return RedirectResponse(url="/login", status_code=303)
    return None


def check_admin(request: Request):
    """
    Call at the top of any admin-only route.
    Returns RedirectResponse to /login if not logged in or not admin, else None.
    Usage:
        redir = check_admin(request)
        if redir: return redir
    """
    role = request.session.get("user_role")
    if not role:
        return RedirectResponse(url="/login", status_code=303)
    if role != "admin":
        return RedirectResponse(url="/login", status_code=303)
    return None