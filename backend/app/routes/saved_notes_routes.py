from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime, timezone
from bson import ObjectId

from app.database.connection import db
from app.dependencies import get_current_user

router = APIRouter(
    prefix="/saved-notes",
    tags=["Saved Notes"]
)


class SavedNoteCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=1)
    subject: str = Field(..., min_length=2, max_length=100)
    class_id: int = Field(..., ge=1, le=12)


# Save a note
@router.post("/")
def save_note(
    note: SavedNoteCreate,
    current_user: dict = Depends(get_current_user)
):
    note_data = {
        "user_id": str(current_user["_id"]),
        "title": note.title,
        "content": note.content,
        "subject": note.subject,
        "class_id": current_user["class_id"],
        "created_at": datetime.now(timezone.utc)
    }

    result = db.saved_notes.insert_one(note_data)

    return {
        "message": "Note saved successfully",
        "note_id": str(result.inserted_id),
        "title": note.title
    }


# Get all saved notes
@router.get("/")
def get_saved_notes(
    current_user: dict = Depends(get_current_user)
):
    notes = list(
        db.saved_notes.find(
            {"user_id": str(current_user["_id"])}
        ).sort("created_at", -1)
    )

    saved_notes = []

    for note in notes:
        saved_notes.append({
            "note_id": str(note["_id"]),
            "title": note["title"],
            "content": note["content"],
            "subject": note["subject"],
            "class_id": note["class_id"],
            "created_at": (
                note["created_at"].isoformat()
                if note.get("created_at")
                else None
            )
        })

    return {
        "message": "Saved notes loaded successfully",
        "total_notes": len(saved_notes),
        "notes": saved_notes
    }


# Get one saved note
@router.get("/{note_id}")
def get_single_note(
    note_id: str,
    current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(note_id):
        raise HTTPException(status_code=400, detail="Invalid note ID")

    note = db.saved_notes.find_one({
        "_id": ObjectId(note_id),
        "user_id": str(current_user["_id"])
    })

    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    return {
        "note_id": str(note["_id"]),
        "title": note["title"],
        "content": note["content"],
        "subject": note["subject"],
        "class_id": note["class_id"],
        "created_at": (
            note["created_at"].isoformat()
            if note.get("created_at")
            else None
        )
    }


# Delete a saved note
@router.delete("/{note_id}")
def delete_saved_note(
    note_id: str,
    current_user: dict = Depends(get_current_user)
):
    if not ObjectId.is_valid(note_id):
        raise HTTPException(status_code=400, detail="Invalid note ID")

    result = db.saved_notes.delete_one({
        "_id": ObjectId(note_id),
        "user_id": str(current_user["_id"])
    })

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Note not found")

    return {
        "message": "Note deleted successfully"
    }