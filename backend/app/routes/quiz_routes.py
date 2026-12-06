
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime, timezone
from typing import Optional
from bson import ObjectId

from app.database.connection import db
from app.dependencies import get_current_user

router = APIRouter(
    prefix="/quizzes",
    tags=["Quiz Management"]
)


# Quiz Creation Schema
class QuizCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = ""
    class_id: int = Field(..., ge=1, le=12)
    subject: str = Field(..., min_length=2, max_length=100)
    duration_minutes: int = Field(..., ge=1, le=300)
    total_questions: int = Field(..., ge=1)


# 1. Create Quiz (Admin Only)
@router.post("/")
def create_quiz(
    quiz: QuizCreate,
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admins can create quizzes"
        )

    quiz_data = quiz.model_dump()

    quiz_data.update({
        "status": "active",
        "created_by": str(current_user["_id"]),
        "created_at": datetime.now(timezone.utc)
    })

    result = db.quizzes.insert_one(quiz_data)

    return {
        "message": "Quiz created successfully",
        "quiz_id": str(result.inserted_id),
        "title": quiz.title
    }


# 2. Get Quiz List
@router.get("/")
def get_quizzes(
    class_id: Optional[int] = None,
    subject: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    filters = {
        "status": "active"
    }

    # Students can view only their own class quizzes
    if current_user.get("role") == "student":

        filters["class_id"] = current_user["class_id"]

        if class_id is not None and class_id != current_user["class_id"]:
            raise HTTPException(
                status_code=403,
                detail="You can only view quizzes for your class"
            )

    # Admins can view quizzes from all classes
    elif current_user.get("role") == "admin":

        if class_id is not None:
            filters["class_id"] = class_id

    else:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    if subject:
        filters["subject"] = subject

    quizzes = list(
        db.quizzes.find(
            filters,
            {"created_by": 0}
        ).sort("created_at", -1)
    )

    quiz_list = []

    for quiz in quizzes:
        quiz_list.append({
            "quiz_id": str(quiz["_id"]),
            "title": quiz["title"],
            "description": quiz.get("description", ""),
            "class_id": quiz["class_id"],
            "subject": quiz["subject"],
            "duration_minutes": quiz["duration_minutes"],
            "total_questions": quiz["total_questions"],
            "created_at": (
                quiz["created_at"].isoformat()
                if quiz.get("created_at")
                else None
            )
        })

    return {
        "message": "Quizzes loaded successfully",
        "total_quizzes": len(quiz_list),
        "quizzes": quiz_list
    }

@router.get("/admin/all")
def get_all_questions_for_admin(
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    items = list(
        db.questions.find({"status": "active"}).sort("created_at", -1)
    )

    return {
        "total_questions": len(items),
        "questions": [
            {
                "question_id": str(item["_id"]),
                "question": item.get("question"),
                "options": item.get("options", []),
                "correct_answer": item.get("correct_answer"),
                "explanation": item.get("explanation", ""),
                "class_id": item.get("class_id"),
                "subject": item.get("subject"),
                "chapter": item.get("chapter"),
                "difficulty": item.get("difficulty", "Medium")
            }
            for item in items
        ]
    }

# 3. Get Single Quiz
@router.get("/{quiz_id}")
def get_single_quiz(
    quiz_id: str,
    current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(quiz_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid quiz ID"
        )

    filters = {
        "_id": ObjectId(quiz_id),
        "status": "active"
    }

    if current_user.get("role") == "student":
        filters["class_id"] = current_user["class_id"]

    elif current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    quiz = db.quizzes.find_one(filters)

    if not quiz:
        raise HTTPException(
            status_code=404,
            detail="Quiz not found"
        )

    return {
        "quiz_id": str(quiz["_id"]),
        "title": quiz["title"],
        "description": quiz.get("description", ""),
        "class_id": quiz["class_id"],
        "subject": quiz["subject"],
        "duration_minutes": quiz["duration_minutes"],
        "total_questions": quiz["total_questions"]
    }

@router.put("/{quiz_id}")
def update_quiz(
    quiz_id: str,
    quiz: QuizCreate,
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    if not ObjectId.is_valid(quiz_id):
        raise HTTPException(status_code=400, detail="Invalid quiz ID")

    result = db.quizzes.update_one(
        {"_id": ObjectId(quiz_id), "status": "active"},
        {"$set": {
            **quiz.model_dump(),
            "updated_at": datetime.now(timezone.utc)
        }}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Quiz not found")

    return {"message": "Quiz updated successfully"}

# 4. Delete Quiz (Admin Only)
@router.delete("/{quiz_id}")
def delete_quiz(
    quiz_id: str,
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admins can delete quizzes"
        )

    if not ObjectId.is_valid(quiz_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid quiz ID"
        )

    result = db.quizzes.update_one(
        {
            "_id": ObjectId(quiz_id),
            "status": "active"
        },
        {
            "$set": {
                "status": "deleted",
                "deleted_at": datetime.now(timezone.utc)
            }
        }
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Quiz not found"
        )

    return {
        "message": "Quiz deleted successfully"
    }
