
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
    # 1. Get student class
    try:
        user_class = current_user.get("class_id")
        class_id = int(user_class)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=400,
            detail="Student class is not assigned to this account."
        )

    if class_id < 1 or class_id > 12:
        raise HTTPException(
            status_code=400,
            detail="Invalid student class."
        )

    # 2. Check requested class
    if request.class_id != class_id:
        raise HTTPException(
            status_code=403,
            detail=(
                f"Class mismatch: Your account is Class {class_id}, "
                f"but requested Class {request.class_id}."
            )
        )

    subject = request.subject.strip()
    chapter = request.chapter.strip()

    if not subject or not chapter:
        raise HTTPException(
            status_code=400,
            detail="Subject and chapter are required."
        )

    chapter_number = request.chapter_number
    medium = request.medium
    language = request.language
    note_type = request.note_type

    # 3. Generate notes
    try:
        content = generate_study_notes(
            class_id=class_id,
            subject=subject,
            chapter=chapter,
            chapter_number=chapter_number,
            medium=medium,
            language=language,
            note_type=note_type
        )

    except Exception as error:
        print("AI NOTES ERROR:", repr(error))
        raise HTTPException(
            status_code=503,
            detail="AI notes generation failed. Check backend logs."
        )

    if not content:
        raise HTTPException(
            status_code=404,
            detail=(
                f"No textbook content found: Class {class_id}, "
                f"Subject {subject}, Chapter {chapter_number}, "
                f"Medium {medium}."
            )
        )

    # 4. Save notes
    title = f"Class {class_id} - {subject} - {chapter}"

    note_record = {
        "user_id": str(current_user["_id"]),
        "title": title,
        "content": content,
        "class_id": class_id,
        "subject": subject,
        "chapter": chapter,
        "chapter_number": chapter_number,
        "medium": medium,
        "language": language,
        "note_type": note_type,
        "created_at": datetime.now(timezone.utc)
    }

    try:
        db.saved_notes.insert_one(note_record)

    except Exception as error:
        print("SAVE NOTES ERROR:", repr(error))
        raise HTTPException(
            status_code=500,
            detail="Notes generated but could not be saved."
        )

    # 5. Return response
    return {
        "title": title,
        "content": content,
        "class_id": class_id,
        "subject": subject,
        "chapter": chapter,
        "chapter_number": chapter_number,
        "medium": medium,
        "language": language,
        "note_type": note_type
    }
