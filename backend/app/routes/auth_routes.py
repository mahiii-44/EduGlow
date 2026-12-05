
from fastapi import (
    APIRouter,
    HTTPException,
    status,
    Depends,
    Request
)
from datetime import datetime, timezone

from app.rate_limiter import limiter

from app.schemas.user import UserRegister, UserLogin
from app.auth import (
    hash_password,
    verify_password,
    create_access_token
)
from app.database.connection import db
from app.dependencies import get_current_user


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# Student Registration
@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(user: UserRegister):

    existing_user = db.users.find_one({
        "email": user.email.lower()
    })

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    student = {
        "name": user.name.strip(),
        "email": user.email.lower(),
        "password": hash_password(user.password),
        "class_id": user.class_id,
        "medium": user.medium,
        "role": "student",
        "created_at": datetime.now(timezone.utc)
    }

    result = db.users.insert_one(student)

    return {
        "message": "Student registered successfully",
        "user_id": str(result.inserted_id),
        "name": student["name"],
        "email": student["email"]
    }


# Student / Admin Login
@router.post("/login")
@limiter.limit("5 per minute")
def login_user(request: Request, user: UserLogin):

    existing_user = db.users.find_one({
        "email": user.email.lower()
    })

    if not existing_user or not verify_password(
        user.password,
        existing_user["password"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token({
        "sub": str(existing_user["_id"]),
        "role": existing_user["role"]
    })

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer",
        "name": existing_user["name"],
        "email": existing_user["email"]
    }


# Get Current User Profile
@router.get("/me")
def get_profile(
    current_user: dict = Depends(get_current_user)
):

    return {
        "id": str(current_user["_id"]),
        "name": current_user["name"],
        "email": current_user["email"],
        "class_id": current_user["class_id"],
        "medium": current_user["medium"],
        "role": current_user["role"]
    }
