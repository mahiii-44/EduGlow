
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import List
from datetime import datetime, timezone
from bson import ObjectId

from app.database.connection import db
from app.dependencies import get_current_user

router = APIRouter(
    prefix="/quiz-attempts",
    tags=["Quiz Attempts & Results"]
)


# Student Answer Schema
class AnswerItem(BaseModel):
    question_id: str
    selected_answer: str


class QuizSubmit(BaseModel):
    answers: List[AnswerItem] = Field(..., min_length=1)


# 1. Start Quiz
@router.post("/{quiz_id}/start")
def start_quiz(
    quiz_id: str,
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "student":
        raise HTTPException(
            status_code=403,
            detail="Only students can attempt quizzes"
        )

    if not ObjectId.is_valid(quiz_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid quiz ID"
        )

    quiz = db.quizzes.find_one({
        "_id": ObjectId(quiz_id),
        "class_id": current_user["class_id"],
        "status": "active"
    })

    if not quiz:
        raise HTTPException(
            status_code=404,
            detail="Quiz not found"
        )

    # Get questions for this quiz's class and subject
    questions = list(db.questions.find({
        "class_id": quiz["class_id"],
        "subject": quiz["subject"],
        "status": "active"
    }))

    if len(questions) < quiz["total_questions"]:
        raise HTTPException(
            status_code=400,
            detail="Not enough questions available for this quiz"
        )

    # Select questions
    selected_questions = questions[:quiz["total_questions"]]

    question_list = []

    for question in selected_questions:
        question_list.append({
            "question_id": str(question["_id"]),
            "question": question["question"],
            "options": question["options"]
        })

    attempt_data = {
        "quiz_id": quiz_id,
        "user_id": str(current_user["_id"]),
        "class_id": current_user["class_id"],
        "subject": quiz["subject"],
        "started_at": datetime.now(timezone.utc),
        "status": "in_progress"
    }

    result = db.quiz_results.insert_one(attempt_data)

    return {
        "message": "Quiz started successfully",
        "attempt_id": str(result.inserted_id),
        "quiz": {
            "quiz_id": quiz_id,
            "title": quiz["title"],
            "duration_minutes": quiz["duration_minutes"],
            "total_questions": len(question_list)
        },
        "questions": question_list
    }


# 2. Submit Quiz and Calculate Score
@router.post("/{attempt_id}/submit")
def submit_quiz(
    attempt_id: str,
    submission: QuizSubmit,
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "student":
        raise HTTPException(
            status_code=403,
            detail="Only students can submit quizzes"
        )

    if not ObjectId.is_valid(attempt_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid attempt ID"
        )

    attempt = db.quiz_results.find_one({
        "_id": ObjectId(attempt_id),
        "user_id": str(current_user["_id"]),
        "status": "in_progress"
    })

    if not attempt:
        raise HTTPException(
            status_code=404,
            detail="Active quiz attempt not found"
        )

    quiz = db.quizzes.find_one({
        "_id": ObjectId(attempt["quiz_id"])
    })

    if not quiz:
        raise HTTPException(
            status_code=404,
            detail="Quiz not found"
        )

    if datetime.now(timezone.utc) > (
        attempt["started_at"].replace(tzinfo=timezone.utc)
        + __import__("datetime").timedelta(
            minutes=quiz["duration_minutes"]
        )
    ):
        db.quiz_results.update_one(
            {"_id": ObjectId(attempt_id)},
            {"$set": {
                "status": "expired",
                "submitted_at": datetime.now(timezone.utc)
            }}
        )
        raise HTTPException(
            status_code=400,
            detail="Quiz time has expired"
        )

    question_ids = []

    for answer in submission.answers:
        if not ObjectId.is_valid(answer.question_id):
            raise HTTPException(
                status_code=400,
                detail="Invalid question ID"
            )

        if answer.question_id in question_ids:
            raise HTTPException(
                status_code=400,
                detail="Duplicate question answers are not allowed"
            )

        question_ids.append(answer.question_id)

    if len(question_ids) != quiz["total_questions"]:
        raise HTTPException(
            status_code=400,
            detail="Please answer all quiz questions"
        )

    questions = list(db.questions.find({
        "_id": {"$in": [ObjectId(qid) for qid in question_ids]},
        "class_id": attempt["class_id"],
        "subject": attempt["subject"],
        "status": "active"
    }))

    if len(questions) != quiz["total_questions"]:
        raise HTTPException(
            status_code=400,
            detail="Some submitted questions are invalid"
        )

    question_map = {
        str(question["_id"]): question
        for question in questions
    }

    score = 0
    answer_results = []

    for answer in submission.answers:
        question = question_map[answer.question_id]

        is_correct = (
            answer.selected_answer == question["correct_answer"]
        )

        if is_correct:
            score += 1

        answer_results.append({
            "question_id": answer.question_id,
            "question": question["question"],
            "selected_answer": answer.selected_answer,
            "correct_answer": question["correct_answer"],
            "is_correct": is_correct,
            "explanation": question.get("explanation", "")
        })

    total_questions = len(questions)
    percentage = round((score / total_questions) * 100, 2)

    result_data = {
        "status": "completed",
        "answers": answer_results,
        "score": score,
        "total_questions": total_questions,
        "percentage": percentage,
        "submitted_at": datetime.now(timezone.utc)
    }

    db.quiz_results.update_one(
        {"_id": ObjectId(attempt_id)},
        {"$set": result_data}
    )

    return {
        "message": "Quiz submitted successfully",
        "result": {
            "attempt_id": attempt_id,
            "score": score,
            "total_questions": total_questions,
            "percentage": percentage,
            "answers": answer_results
        }
    }


# 3. Get Student Quiz History
@router.get("/history")
def get_quiz_history(
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "student":
        raise HTTPException(
            status_code=403,
            detail="Only students can view quiz history"
        )

    attempts = list(db.quiz_results.find({
        "user_id": str(current_user["_id"])
    }).sort("started_at", -1))

    history = []

    for attempt in attempts:
        history.append({
            "attempt_id": str(attempt["_id"]),
            "quiz_id": attempt["quiz_id"],
            "subject": attempt.get("subject"),
            "score": attempt.get("score"),
            "total_questions": attempt.get("total_questions"),
            "percentage": attempt.get("percentage"),
            "status": attempt["status"],
            "started_at": (
                attempt["started_at"].isoformat()
                if attempt.get("started_at")
                else None
            ),
            "submitted_at": (
                attempt["submitted_at"].isoformat()
                if attempt.get("submitted_at")
                else None
            )
        })

    return {
        "message": "Quiz history loaded successfully",
        "total_attempts": len(history),
        "history": history
    }
