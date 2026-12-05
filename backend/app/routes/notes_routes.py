
from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime, timezone

from app.schemas.notes import NotesRequest, NotesResponse
from app.ai.notes_service import generate_study_notes
from app.database.connection import db
from app.dependencies import get_current_user


router = APIRouter(
    prefix="/notes",
    tags=["AI Notes Generation"]
)


@router.post("/generate", response_model=NotesResponse)
def generate_notes(
    request: NotesRequest,
    current_user: dict = Depends(get_current_user)
):
    # Use the class assigned to the logged-in student
    class_id = current_user["class_id"]

    # Generate notes using textbook RAG
    content = generate_study_notes(
        class_id=class_id,
        subject=request.subject,
        chapter=request.chapter,
        language=request.language,
        note_type=request.note_type
    )

    if not content:
        raise HTTPException(
            status_code=503,
            detail="Unable to generate notes. Please try again."
        )

    title = f"Class {class_id} - {request.subject} - {request.chapter}"

    # Save generated notes in MongoDB
    note_record = {
        "user_id": str(current_user["_id"]),
        "title": title,
        "content": content,
        "class_id": class_id,
        "subject": request.subject,
        "chapter": request.chapter,
        "language": request.language,
        "note_type": request.note_type,
        "created_at": datetime.now(timezone.utc)
    }

    result = db.saved_notes.insert_one(note_record)

    return {
        "title": title,
        "content": content,
        "class_id": class_id,
        "subject": request.subject,
        "chapter": request.chapter,
        "language": request.language,
        "note_type": request.note_type
    }
