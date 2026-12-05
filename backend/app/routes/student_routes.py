from fastapi import APIRouter, Depends

from app.database.connection import db
from app.dependencies import get_current_user

router = APIRouter(
    prefix="/student",
    tags=["Student Dashboard"]
)

@router.get("/dashboard")
def student_dashboard(current_user: dict = Depends(get_current_user)):

    user_id = str(current_user["_id"])

    quiz_count = db.quiz_results.count_documents({
        "user_id": user_id
    })

    saved_notes_count = db.saved_notes.count_documents({
        "user_id": user_id
    })

    chat_count = db.chat_history.count_documents({
        "user_id": user_id
    })

    return {
        "message": "Student dashboard loaded successfully",
        "student": {
            "name": current_user["name"],
            "email": current_user["email"],
            "class_id": current_user["class_id"],
            "medium": current_user["medium"]
        },
        "statistics": {
            "quizzes_completed": quiz_count,
            "saved_notes": saved_notes_count,
            "doubts_asked": chat_count
        }
    }