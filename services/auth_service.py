from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session
from models.user import User
from schemas.auth import UserRegisterRequest, UserLoginRequest
from core.security import hash_password, verify_password, create_access_token
from core.exceptions import AuthenticationError, ValidationError
from core.logging_config import logger

class AuthService:
    def register_user(self, db: Session, req: UserRegisterRequest) -> Dict[str, Any]:
        """Registers a new user, hashes password, and creates an access token."""
        # Check if email is already taken
        existing = db.query(User).filter(User.email == req.email.lower().strip()).first()
        if existing:
            raise ValidationError(
                message="An account with this email address already exists.",
                details={"email": req.email}
            )

        # First user is automatically assigned as admin
        user_count = db.query(User).count()
        role = "admin" if user_count == 0 else "user"

        new_user = User(
            email=req.email.lower().strip(),
            hashed_password=hash_password(req.password),
            full_name=req.full_name.strip() if req.full_name else None,
            role=role,
            is_active=True
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        logger.info(f"Registered new user {new_user.email} (role: {new_user.role})")

        token = create_access_token(data={"sub": new_user.id, "email": new_user.email, "role": new_user.role})
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": new_user.to_dict()
        }

    def authenticate_user(self, db: Session, req: UserLoginRequest) -> Dict[str, Any]:
        """Validates credentials and returns an access token."""
        user = db.query(User).filter(User.email == req.email.lower().strip()).first()
        if not user or not verify_password(req.password, user.hashed_password):
            raise AuthenticationError(
                message="Invalid email or password",
                details={"email": req.email}
            )

        if not user.is_active:
            raise AuthenticationError(
                message="This user account has been deactivated.",
                details={"email": req.email}
            )

        token = create_access_token(data={"sub": user.id, "email": user.email, "role": user.role})
        logger.info(f"User authenticated: {user.email}")
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": user.to_dict()
        }

    def get_user_by_id(self, db: Session, user_id: str) -> Optional[User]:
        return db.query(User).filter(User.id == user_id).first()

    def list_users(self, db: Session, limit: int = 50) -> List[Dict[str, Any]]:
        users = db.query(User).order_by(User.created_at.desc()).limit(limit).all()
        return [u.to_dict() for u in users]

auth_service = AuthService()
