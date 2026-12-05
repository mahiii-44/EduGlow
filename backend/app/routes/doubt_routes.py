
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
    class_id = current_user["class_id"]
    user_id = str(current_user["_id"])

    # Create or validate conversation ID
    conversation_id = doubt.conversation_id

    if conversation_id:
        existing_conversation = db.chat_history.find_one({
            "conversation_id": conversation_id,
            "user_id": user_id
        })

        if not existing_conversation:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )
    else:
        conversation_id = str(uuid4())

    # Retrieve previous conversation messages
    previous_messages = list(
        db.chat_history.find(
            {
                "conversation_id": conversation_id,
                "user_id": user_id
            },
            {
                "_id": 0,
                "question": 1,
                "answer": 1
            }
        ).sort("created_at", -1).limit(5)
    )

    # Convert messages into chronological order
    previous_messages.reverse()

    # Generate AI answer with conversation memory
    answer = ask_textbook_question(
        question=doubt.question,
        class_id=class_id,
        subject=doubt.subject,
        language=doubt.language,
        conversation_history=previous_messages
    )

    # Save current conversation message
    chat_record = {
        "conversation_id": conversation_id,
        "user_id": user_id,
        "question": doubt.question,
        "answer": answer,
        "class_id": class_id,
        "subject": doubt.subject,
        "language": doubt.language,
        "created_at": datetime.now(timezone.utc)
    }

    db.chat_history.insert_one(chat_record)

    return {
        "question": doubt.question,
        "answer": answer,
        "class_id": class_id,
        "subject": doubt.subject,
        "language": doubt.language,
        "conversation_id": conversation_id
    }
