import os
import secrets

from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Header,
    status
)

from pydantic import BaseModel, EmailStr, Field

from app.database.connection import db
from app.auth import hash_password
from app.dependencies import get_current_user


router = APIRouter(
    prefix="/admin",
    tags=["Admin Management"]
)


# Admin registration schema
class AdminCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8)


# Check admin access
def require_admin(
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )

    return current_user


# Create the first admin account securely
@router.post("/setup")
def create_first_admin(
    admin: AdminCreate,
    setup_key: str = Header(
        ...,
        alias="X-Admin-Setup-Key"
    )
):
    expected_key = os.getenv("ADMIN_SETUP_KEY")

    if not expected_key:
        raise HTTPException(
            status_code=500,
            detail="Admin setup key is not configured"
        )

    if not secrets.compare_digest(setup_key, expected_key):
        raise HTTPException(
            status_code=403,
            detail="Invalid admin setup key"
        )

    if db.users.count_documents({"role": "admin"}) > 0:
        raise HTTPException(
            status_code=403,
            detail="Admin account already exists"
        )

    email = admin.email.lower()

    if db.users.find_one({"email": email}):
        raise HTTPException(
            status_code=400,
            detail="This email is already registered"
        )

    admin_data = {
        "name": admin.name.strip(),
        "email": email,
        "password": hash_password(admin.password),
        "class_id": 1,
        "medium": "English",
        "role": "admin",
        "created_at": datetime.now(timezone.utc)
    }

    result = db.users.insert_one(admin_data)

    db.admins.insert_one({
        "user_id": str(result.inserted_id),
        "name": admin_data["name"],
        "email": email,
        "role": "admin",
        "created_at": admin_data["created_at"]
    })

    return {
        "message": "Admin account created successfully",
        "admin_id": str(result.inserted_id),
        "name": admin_data["name"],
        "email": email
    }


# Admin dashboard
@router.get("/dashboard")
def admin_dashboard(
    current_admin: dict = Depends(require_admin)
):

    total_students = db.users.count_documents({
        "role": "student"
    })

    total_admins = db.users.count_documents({
        "role": "admin"
    })

    total_quizzes = db.quizzes.count_documents({
        "status": "active"
    })

    total_study_materials = db.study_materials.count_documents({
        "status": "active"
    })

    total_questions = db.questions.count_documents({})

    total_feedback = db.feedback.count_documents({})

    return {
        "message": "Admin dashboard loaded successfully",
        "admin": {
            "name": current_admin["name"],
            "email": current_admin["email"]
        },
        "statistics": {
            "total_students": total_students,
            "total_admins": total_admins,
            "total_quizzes": total_quizzes,
            "total_study_materials": total_study_materials,
            "total_questions": total_questions,
            "total_feedback": total_feedback
        }
    }


# Get all registered students
@router.get("/students")
def get_all_students(
    current_admin: dict = Depends(require_admin)
):

    students = list(
        db.users.find(
            {"role": "student"},
            {
                "_id": 1,
                "name": 1,
                "email": 1,
                "class_id": 1,
                "medium": 1,
                "created_at": 1
            }
        ).sort("created_at", -1)
    )

    student_list = []

    for student in students:
        student_list.append({
            "student_id": str(student["_id"]),
            "name": student.get("name"),
            "email": student.get("email"),
            "class_id": student.get("class_id"),
            "medium": student.get("medium"),
            "created_at": (
                student["created_at"].isoformat()
                if student.get("created_at")
                else None
            )
        })

    return {
        "message": "Students loaded successfully",
        "total_students": len(student_list),
        "students": student_list
    }