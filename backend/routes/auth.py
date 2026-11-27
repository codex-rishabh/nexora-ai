from typing import List
from fastapi import APIRouter, status
from backend.dependencies import DbSession, CurrentUser, AdminUser
from schemas.auth import UserRegisterRequest, UserLoginRequest, TokenResponse, UserResponse
from services.auth_service import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegisterRequest, db: DbSession):
    """Registers a new user account and returns a valid JWT access token."""
    result = auth_service.register_user(db=db, req=payload)
    return result

@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login(payload: UserLoginRequest, db: DbSession):
    """Authenticates an existing user and returns an access token."""
    result = auth_service.authenticate_user(db=db, req=payload)
    return result

@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def get_current_user_profile(current_user: CurrentUser):
    """Returns the profile of the currently authenticated user."""
    return current_user.to_dict()

@router.get("/users", response_model=List[UserResponse], status_code=status.HTTP_200_OK)
def list_all_users(admin: AdminUser, db: DbSession):
    """Lists all registered users (Admin-only)."""
    return auth_service.list_users(db)
