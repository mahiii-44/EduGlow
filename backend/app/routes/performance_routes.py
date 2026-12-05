
from fastapi import APIRouter, Depends

from app.database.connection import db
from app.dependencies import get_current_user

router = APIRouter(
    prefix="/performance",
    tags=["Student Performance Analytics"]
)


@router.get("/dashboard")
def get_performance_dashboard(
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "student":
        from fastapi import HTTPException

        raise HTTPException(
            status_code=403,
            detail="Only students can view performance analytics"
        )

    user_id = str(current_user["_id"])

    attempts = list(
        db.quiz_results.find({
            "user_id": user_id,
            "status": "completed"
        }).sort("submitted_at", -1)
    )

    total_quizzes = len(attempts)

    if total_quizzes == 0:
        return {
            "message": "Performance analytics loaded successfully",
            "student": {
                "name": current_user["name"],
                "class_id": current_user["class_id"]
            },
            "overall_performance": {
                "total_quizzes": 0,
                "average_percentage": 0,
                "highest_percentage": 0,
                "total_correct_answers": 0,
                "total_questions": 0
            },
            "subject_wise_performance": [],
            "recent_attempts": []
        }

    percentages = [
        attempt.get("percentage", 0)
        for attempt in attempts
    ]

    average_percentage = round(
        sum(percentages) / total_quizzes, 2
    )

    highest_percentage = max(percentages)

    total_correct = sum(
        attempt.get("score", 0)
        for attempt in attempts
    )

    total_questions = sum(
        attempt.get("total_questions", 0)
        for attempt in attempts
    )

    subject_data = {}

    for attempt in attempts:
        subject = attempt.get("subject", "Other")

        if subject not in subject_data:
            subject_data[subject] = {
                "total_quizzes": 0,
                "total_percentage": 0,
                "highest_percentage": 0,
                "total_correct_answers": 0,
                "total_questions": 0
            }

        data = subject_data[subject]

        data["total_quizzes"] += 1
        data["total_percentage"] += attempt.get("percentage", 0)
        data["highest_percentage"] = max(
            data["highest_percentage"],
            attempt.get("percentage", 0)
        )
        data["total_correct_answers"] += attempt.get("score", 0)
        data["total_questions"] += attempt.get("total_questions", 0)

    subject_wise_performance = []

    for subject, data in subject_data.items():
        subject_wise_performance.append({
            "subject": subject,
            "total_quizzes": data["total_quizzes"],
            "average_percentage": round(
                data["total_percentage"] / data["total_quizzes"], 2
            ),
            "highest_percentage": data["highest_percentage"],
            "total_correct_answers": data["total_correct_answers"],
            "total_questions": data["total_questions"]
        })

    recent_attempts = []

    for attempt in attempts[:5]:
        recent_attempts.append({
            "attempt_id": str(attempt["_id"]),
            "quiz_id": attempt["quiz_id"],
            "subject": attempt.get("subject"),
            "score": attempt.get("score", 0),
            "total_questions": attempt.get("total_questions", 0),
            "percentage": attempt.get("percentage", 0),
            "submitted_at": (
                attempt["submitted_at"].isoformat()
                if attempt.get("submitted_at")
                else None
            )
        })

    return {
        "message": "Performance analytics loaded successfully",
        "student": {
            "name": current_user["name"],
            "class_id": current_user["class_id"]
        },
        "overall_performance": {
            "total_quizzes": total_quizzes,
            "average_percentage": average_percentage,
            "highest_percentage": highest_percentage,
            "total_correct_answers": total_correct,
            "total_questions": total_questions
        },
        "subject_wise_performance": subject_wise_performance,
        "recent_attempts": recent_attempts
    }
