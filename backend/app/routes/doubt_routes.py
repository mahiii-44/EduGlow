
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request
)

from datetime import datetime, timezone
from uuid import uuid4

from app.rate_limiter import limiter
from app.schemas.doubt import DoubtRequest, DoubtResponse
from app.ai.rag_service import ask_textbook_question
from app.database.connection import db
from app.dependencies import get_current_user


router = APIRouter(
    prefix="/doubts",
    tags=["AI Doubt Assistant"]
)


@router.post("/ask", response_model=DoubtResponse)
@limiter.limit("10 per minute")
def ask_doubt(
    request: Request,
    doubt: DoubtRequest,
    current_user: dict = Depends(get_current_user)
):

    class_id = current_user.get("class_id")
    user_id = str(current_user["_id"])

    if not class_id:
        raise HTTPException(
            status_code=400,
            detail="Student class information not found."
        )

    conversation_id = doubt.conversation_id

    if conversation_id:
        existing = db.chat_history.find_one({
            "conversation_id": conversation_id,
            "user_id": user_id
        })

        if not existing:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )
    else:
        conversation_id = str(uuid4())

    previous_messages = list(
        db.chat_history.find(
            {
                "conversation_id": conversation_id,
                "user_id": user_id
            },
            {
                "_id": 0,
                "question": 1,
                "answer": 1,
                "chapter_number": 1
            }
        ).sort("created_at", -1).limit(5)
    )

    previous_messages.reverse()

    chapter_number = doubt.chapter_number

    if chapter_number is None and previous_messages:
        chapter_number = previous_messages[-1].get("chapter_number")

    # Validate selected subject for this class and medium.
    subject_exists = db.subjects.find_one({
        "class_id": class_id,
        "subject_name": doubt.subject,
        "medium": "Tamil" if doubt.language == "Tanglish" else doubt.language,
        "status": "active"
    })

    # Permit a subject if textbook chunks exist for it.
    if not subject_exists:
        textbook_exists = db.textbook_chunks.find_one({
            "class_id": class_id,
            "subject_name": doubt.subject,
            "medium": "Tamil" if doubt.language == "Tanglish" else doubt.language,
            "status": "active"
        })

        if not textbook_exists:
            raise HTTPException(
                status_code=404,
                detail="Subject textbook not found for this class and medium."
            )

    if chapter_number is not None:
        chapter_exists = db.textbook_chunks.find_one({
            "class_id": class_id,
            "subject_name": doubt.subject,
            "chapter_number": chapter_number,
            "medium": "Tamil" if doubt.language == "Tanglish" else doubt.language,
            "status": "active"
        })

        if not chapter_exists:
            raise HTTPException(
                status_code=404,
                detail="Chapter not found for the selected subject."
            )

    try:
        answer = ask_textbook_question(
            question=doubt.question,
            class_id=class_id,
            subject=doubt.subject,
            language=doubt.language,
            conversation_history=previous_messages,
            chapter_number=chapter_number
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate AI answer."
        ) from exc

    chat_record = {
        "conversation_id": conversation_id,
        "user_id": user_id,
        "question": doubt.question,
        "answer": answer,
        "class_id": class_id,
        "subject": doubt.subject,
        "language": doubt.language,
        "chapter_number": chapter_number,
        "created_at": datetime.now(timezone.utc)
    }

    db.chat_history.insert_one(chat_record)

    return {
        "question": doubt.question,
        "answer": answer,
        "class_id": class_id,
        "subject": doubt.subject,
        "language": doubt.language,
        "chapter_number": chapter_number,
        "conversation_id": conversation_id
    }
