
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime, timezone
from typing import List, Optional
from bson import ObjectId

from app.database.connection import db
from app.dependencies import get_current_user


router = APIRouter(
    prefix="/questions",
    tags=["Question Bank Management"]
)


# Question Creation Schema
class QuestionCreate(BaseModel):
    question: str = Field(..., min_length=5, max_length=2000)
    options: List[str] = Field(..., min_length=4, max_length=4)
    correct_answer: str = Field(..., min_length=1)
    explanation: str = ""
    class_id: int = Field(..., ge=1, le=12)
    subject: str = Field(..., min_length=2, max_length=100)
    chapter: str = Field(..., min_length=1, max_length=200)
    difficulty: str = Field(default="Medium")


# 1. Create Question (Admin Only)
@router.post("/")
def create_question(
    question: QuestionCreate,
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admins can create questions"
        )

    if question.correct_answer not in question.options:
        raise HTTPException(
            status_code=400,
            detail="Correct answer must match one of the options"
        )

    if question.difficulty not in ["Easy", "Medium", "Hard"]:
        raise HTTPException(
            status_code=400,
            detail="Difficulty must be Easy, Medium or Hard"
        )

    question_data = question.model_dump()

    question_data.update({
        "status": "active",
        "created_by": str(current_user["_id"]),
        "created_at": datetime.now(timezone.utc)
    })

    result = db.questions.insert_one(question_data)

    return {
        "message": "Question created successfully",
        "question_id": str(result.inserted_id),
        "question": question.question
    }


# 2. Get Questions (Students and Admins)
@router.get("/")
def get_questions(
    class_id: Optional[int] = None,
    subject: Optional[str] = None,
    chapter: Optional[str] = None,
    difficulty: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    filters = {
        "status": "active"
    }

    if current_user.get("role") == "student":
        filters["class_id"] = current_user["class_id"]

        if class_id is not None and class_id != current_user["class_id"]:
            raise HTTPException(
                status_code=403,
                detail="You can only view questions for your class"
            )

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

    if chapter:
        filters["chapter"] = chapter

    if difficulty:
        if difficulty not in ["Easy", "Medium", "Hard"]:
            raise HTTPException(
                status_code=400,
                detail="Invalid difficulty level"
            )

        filters["difficulty"] = difficulty

    questions = list(
        db.questions.find(
            filters,
            {
                "correct_answer": 0,
                "created_by": 0
            }
        ).sort("created_at", -1)
    )

    question_list = []

    for item in questions:
        question_list.append({
            "question_id": str(item["_id"]),
            "question": item["question"],
            "options": item["options"],
            "explanation": item.get("explanation", ""),
            "class_id": item["class_id"],
            "subject": item["subject"],
            "chapter": item["chapter"],
            "difficulty": item.get("difficulty", "Medium")
        })

    return {
        "message": "Questions loaded successfully",
        "total_questions": len(question_list),
        "questions": question_list
    }


# 3. Get All Questions for Admin
# IMPORTANT: Keep this before /{question_id}
@router.get("/admin/all")
def get_all_questions_for_admin(
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    items = list(
        db.questions.find(
            {"status": "active"}
        ).sort("created_at", -1)
    )

    question_list = []

    for item in items:
        question_list.append({
            "question_id": str(item["_id"]),
            "question": item.get("question", ""),
            "options": item.get("options", []),
            "correct_answer": item.get("correct_answer", ""),
            "explanation": item.get("explanation", ""),
            "class_id": item.get("class_id"),
            "subject": item.get("subject", ""),
            "chapter": item.get("chapter", ""),
            "difficulty": item.get("difficulty", "Medium")
        })

    return {
        "message": "Admin questions loaded successfully",
        "total_questions": len(question_list),
        "questions": question_list
    }


# 4. Get Single Question
@router.get("/{question_id}")
def get_single_question(
    question_id: str,
    current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(question_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid question ID"
        )

    filters = {
        "_id": ObjectId(question_id),
        "status": "active"
    }

    if current_user.get("role") == "student":
        filters["class_id"] = current_user["class_id"]

    elif current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    question = db.questions.find_one(
        filters,
        {
            "correct_answer": 0,
            "created_by": 0
        }
    )

    if not question:
        raise HTTPException(
            status_code=404,
            detail="Question not found"
        )

    return {
        "question_id": str(question["_id"]),
        "question": question["question"],
        "options": question["options"],
        "explanation": question.get("explanation", ""),
        "class_id": question["class_id"],
        "subject": question["subject"],
        "chapter": question["chapter"],
        "difficulty": question.get("difficulty", "Medium")
    }


# 5. Update Question (Admin Only)
@router.put("/{question_id}")
def update_question(
    question_id: str,
    updated_question: QuestionCreate,
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admins can update questions"
        )

    if not ObjectId.is_valid(question_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid question ID"
        )

    if updated_question.correct_answer not in updated_question.options:
        raise HTTPException(
            status_code=400,
            detail="Correct answer must match one of the options"
        )

    if updated_question.difficulty not in ["Easy", "Medium", "Hard"]:
        raise HTTPException(
            status_code=400,
            detail="Difficulty must be Easy, Medium or Hard"
        )

    result = db.questions.update_one(
        {
            "_id": ObjectId(question_id),
            "status": "active"
        },
        {
            "$set": {
                **updated_question.model_dump(),
                "updated_at": datetime.now(timezone.utc)
            }
        }
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Question not found"
        )

    return {
        "message": "Question updated successfully",
        "question_id": question_id
    }


# 6. Delete Question (Admin Only - Soft Delete)
@router.delete("/{question_id}")
def delete_question(
    question_id: str,
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admins can delete questions"
        )

    if not ObjectId.is_valid(question_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid question ID"
        )

    result = db.questions.update_one(
        {
            "_id": ObjectId(question_id),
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
            detail="Question not found"
        )

    return {
        "message": "Question deleted successfully"
    }
