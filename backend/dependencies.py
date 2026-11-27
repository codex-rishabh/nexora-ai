from typing import Annotated, Optional
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from core.database import get_db
from core.security import decode_access_token
from core.exceptions import AuthenticationError, AuthorizationError
from models.user import User

# Modern Annotated dependency alias for database session
DbSession = Annotated[Session, Depends(get_db)]

# HTTP Bearer authentication scheme
security_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db)
) -> User:
    """Authenticates the user via JWT Bearer token and returns the User model."""
    if not credentials:
        raise AuthenticationError(message="Authentication token required")

    token = credentials.credentials
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise AuthenticationError(message="Invalid or expired authentication token")

    user = db.query(User).filter(User.id == payload["sub"]).first()
    if not user:
        raise AuthenticationError(message="User not found")
    if not user.is_active:
        raise AuthenticationError(message="User account is deactivated")
    return user

def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """Optionally authenticates the user; returns None if guest or invalid token."""
    if not credentials:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        if payload and "sub" in payload:
            return db.query(User).filter(User.id == payload["sub"]).first()
    except Exception:
        pass
    return None

def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Enforces admin role authorization."""
    if current_user.role != "admin":
        raise AuthorizationError(message="Administrator access required")
    return current_user

CurrentUser = Annotated[User, Depends(get_current_user)]
OptionalUser = Annotated[Optional[User], Depends(get_optional_current_user)]
AdminUser = Annotated[User, Depends(require_admin)]
