
from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime, timezone

from app.schemas.feedback import (
    FeedbackCreate,
    FeedbackStatusUpdate
)
from app.database.connection import db
from app.dependencies import get_current_user


router = APIRouter(
    prefix="/feedback",
    tags=["Feedback Management"]
)


# Student submits feedback
@router.post("/")
def submit_feedback(
    feedback: FeedbackCreate,
    current_user: dict = Depends(get_current_user)
):
    feedback_record = {
        "user_id": str(current_user["_id"]),
        "student_name": current_user["name"],
        "category": feedback.category,
        "message": feedback.message,
        "rating": feedback.rating,
        "status": "Pending",
        "created_at": datetime.now(timezone.utc)
    }

    result = db.feedback.insert_one(feedback_record)

    return {
        "message": "Feedback submitted successfully",
        "feedback_id": str(result.inserted_id)
    }


# Student views their feedback
@router.get("/my-feedback")
def get_my_feedback(
    current_user: dict = Depends(get_current_user)
):
    records = list(
        db.feedback.find({
            "user_id": str(current_user["_id"])
        }).sort("created_at", -1)
    )

    feedback_list = []

    for item in records:
        feedback_list.append({
            "feedback_id": str(item["_id"]),
            "category": item.get("category"),
            "message": item.get("message"),
            "rating": item.get("rating"),
            "status": item.get("status"),
            "created_at": (
                item["created_at"].isoformat()
                if item.get("created_at")
                else None
            )
        })

    return {
        "total_feedback": len(feedback_list),
        "feedback": feedback_list
    }


# Admin views all feedback
@router.get("/admin/all")
def get_all_feedback(
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    records = list(
        db.feedback.find().sort("created_at", -1)
    )

    feedback_list = []

    for item in records:
        feedback_list.append({
            "feedback_id": str(item["_id"]),
            "student_name": item.get("student_name"),
            "category": item.get("category"),
            "message": item.get("message"),
            "rating": item.get("rating"),
            "status": item.get("status"),
            "created_at": (
                item["created_at"].isoformat()
                if item.get("created_at")
                else None
            )
        })

    return {
        "total_feedback": len(feedback_list),
        "feedback": feedback_list
    }


# Admin updates feedback status
@router.put("/admin/{feedback_id}/status")
def update_feedback_status(
    feedback_id: str,
    status_data: FeedbackStatusUpdate,
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    from bson import ObjectId

    if not ObjectId.is_valid(feedback_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid feedback ID"
        )

    result = db.feedback.update_one(
        {"_id": ObjectId(feedback_id)},
        {
            "$set": {
                "status": status_data.status,
                "updated_at": datetime.now(timezone.utc)
            }
        }
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Feedback not found"
        )

    return {
        "message": "Feedback status updated successfully",
        "status": status_data.status
    }
