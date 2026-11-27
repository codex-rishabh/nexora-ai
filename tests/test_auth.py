import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from core.database import SessionLocal
from backend.main import app
from core.security import hash_password, verify_password, create_access_token, decode_access_token
from services.auth_service import auth_service
from schemas.auth import UserRegisterRequest, UserLoginRequest

client = TestClient(app)

def test_security_hashing_and_jwt():
    """Verify bcrypt hashing and JWT token round-trip."""
    raw_pass = "SecurePass123!"
    hashed = hash_password(raw_pass)
    assert hashed != raw_pass
    assert verify_password(raw_pass, hashed) is True
    assert verify_password("WrongPass", hashed) is False

    payload = {"sub": "user_abc_123", "email": "test@nexora.ai", "role": "admin"}
    token = create_access_token(payload)
    decoded = decode_access_token(token)
    assert decoded is not None
    assert decoded["sub"] == "user_abc_123"
    assert decoded["email"] == "test@nexora.ai"
    assert decoded["role"] == "admin"

def test_auth_service_registration_and_login():
    """Verify user registration, duplicate prevention, and login via AuthService."""
    db: Session = SessionLocal()
    unique_email = f"user_{uuid.uuid4().hex[:8]}@example.com"
    raw_pass = "myPassword99!"

    try:
        # 1. Register User
        reg_req = UserRegisterRequest(email=unique_email, password=raw_pass, full_name="Test User")
        reg_res = auth_service.register_user(db=db, req=reg_req)
        assert "access_token" in reg_res
        assert reg_res["user"]["email"] == unique_email
        user_id = reg_res["user"]["id"]

        # 2. Duplicate Registration Rejection
        with pytest.raises(Exception):
            auth_service.register_user(db=db, req=reg_req)

        # 3. Successful Login
        login_req = UserLoginRequest(email=unique_email, password=raw_pass)
        login_res = auth_service.authenticate_user(db=db, req=login_req)
        assert "access_token" in login_res
        assert login_res["user"]["id"] == user_id

        # 4. Failed Login (Wrong password)
        with pytest.raises(Exception):
            auth_service.authenticate_user(db=db, req=UserLoginRequest(email=unique_email, password="WrongPassword!"))

        # 5. Failed Login (Non-existent email)
        with pytest.raises(Exception):
            auth_service.authenticate_user(db=db, req=UserLoginRequest(email="nonexistent@example.com", password="any"))

    finally:
        db.close()

def test_api_auth_endpoints_flow():
    """Verify REST API /register, /login, and /me endpoints."""
    unique_email = f"api_user_{uuid.uuid4().hex[:8]}@example.com"
    password = "SuperSecretPassword123"

    # Register
    reg_res = client.post(
        "/api/v1/auth/register",
        json={"email": unique_email, "password": password, "full_name": "API Tester"}
    )
    assert reg_res.status_code == 201
    data = reg_res.json()
    assert "access_token" in data
    token = data["access_token"]
    assert data["user"]["email"] == unique_email

    # Access /me with Token
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["email"] == unique_email
    assert me_data["full_name"] == "API Tester"

    # Access /me without Token should fail (401)
    unauth_res = client.get("/api/v1/auth/me")
    assert unauth_res.status_code == 401

    # Login
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": unique_email, "password": password}
    )
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()

def test_api_admin_users_endpoint_rbac():
    """Verify role-based access control on /users endpoint."""
    admin_email = f"admin_{uuid.uuid4().hex[:8]}@example.com"
    user_email = f"regular_{uuid.uuid4().hex[:8]}@example.com"

    # Register Admin user (manually set role to admin)
    db: Session = SessionLocal()
    try:
        from models.user import User
        admin_user = User(
            email=admin_email,
            hashed_password=hash_password("adminpass"),
            full_name="Admin",
            role="admin"
        )
        reg_user = User(
            email=user_email,
            hashed_password=hash_password("userpass"),
            full_name="Regular",
            role="user"
        )
        db.add_all([admin_user, reg_user])
        db.commit()
        db.refresh(admin_user)
        db.refresh(reg_user)

        admin_token = create_access_token({"sub": admin_user.id, "email": admin_user.email, "role": "admin"})
        user_token = create_access_token({"sub": reg_user.id, "email": reg_user.email, "role": "user"})

        # Regular user accessing admin endpoint -> 403 Forbidden
        forbidden_res = client.get("/api/v1/auth/users", headers={"Authorization": f"Bearer {user_token}"})
        assert forbidden_res.status_code == 403

        # Admin user accessing admin endpoint -> 200 OK
        ok_res = client.get("/api/v1/auth/users", headers={"Authorization": f"Bearer {admin_token}"})
        assert ok_res.status_code == 200
        assert len(ok_res.json()) >= 2
    finally:
        db.close()
