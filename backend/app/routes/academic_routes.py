
from fastapi import APIRouter, HTTPException

from app.database.connection import db

router = APIRouter(
    prefix="/academic",
    tags=["Academic Management"]
)


# Initialize Classes 1 to 12
@router.post("/initialize-classes")
def initialize_classes():

    classes = []

    for class_id in range(1, 13):
        classes.append({
            "class_id": class_id,
            "class_name": f"Class {class_id}",
            "mediums": ["Tamil", "English"],
            "status": "active"
        })

    for class_data in classes:
        db.classes.update_one(
            {"class_id": class_data["class_id"]},
            {"$set": class_data},
            upsert=True
        )

    return {
        "message": "Classes initialized successfully",
        "total_classes": len(classes),
        "classes": classes
    }


# Get all classes
@router.get("/classes")
def get_classes():

    classes = list(
        db.classes.find(
            {},
            {"_id": 0}
        ).sort("class_id", 1)
    )

    return {
        "total_classes": len(classes),
        "classes": classes
    }


# Add a subject
@router.post("/subjects")
def add_subject(
    class_id: int,
    subject_name: str,
    medium: str = "Tamil"
):

    if class_id < 1 or class_id > 12:
        raise HTTPException(
            status_code=400,
            detail="Class must be between 1 and 12"
        )

    if medium not in ["Tamil", "English"]:
        raise HTTPException(
            status_code=400,
            detail="Medium must be Tamil or English"
        )

    subject_name = subject_name.strip()

    if not subject_name:
        raise HTTPException(
            status_code=400,
            detail="Subject name cannot be empty"
        )

    existing = db.subjects.find_one({
        "class_id": class_id,
        "subject_name": subject_name,
        "medium": medium
    })

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Subject already exists"
        )

    subject = {
        "class_id": class_id,
        "subject_name": subject_name,
        "medium": medium,
        "status": "active"
    }

    result = db.subjects.insert_one(subject)

    return {
        "message": "Subject added successfully",
        "subject_id": str(result.inserted_id),
        "subject": subject
    }


# Get subjects by class
@router.get("/classes/{class_id}/subjects")
def get_subjects(class_id: int):

    if class_id < 1 or class_id > 12:
        raise HTTPException(
            status_code=400,
            detail="Class must be between 1 and 12"
        )

    subjects = list(
        db.subjects.find(
            {
                "class_id": class_id,
                "status": "active"
            },
            {"_id": 0}
        ).sort("subject_name", 1)
    )

    return {
        "class_id": class_id,
        "total_subjects": len(subjects),
        "subjects": subjects
    }


# Add a chapter
@router.post("/chapters")
def add_chapter(
    class_id: int,
    subject_name: str,
    chapter_number: int,
    chapter_title: str,
    medium: str = "Tamil"
):

    if class_id < 1 or class_id > 12:
        raise HTTPException(
            status_code=400,
            detail="Class must be between 1 and 12"
        )

    if chapter_number < 1:
        raise HTTPException(
            status_code=400,
            detail="Chapter number must be at least 1"
        )

    if medium not in ["Tamil", "English"]:
        raise HTTPException(
            status_code=400,
            detail="Medium must be Tamil or English"
        )

    subject_name = subject_name.strip()
    chapter_title = chapter_title.strip()

    if not subject_name or not chapter_title:
        raise HTTPException(
            status_code=400,
            detail="Subject name and chapter title are required"
        )

    subject = db.subjects.find_one({
        "class_id": class_id,
        "subject_name": subject_name,
        "medium": medium,
        "status": "active"
    })

    if not subject:
        raise HTTPException(
            status_code=404,
            detail="Subject not found. Add the subject first."
        )

    existing = db.chapters.find_one({
        "class_id": class_id,
        "subject_name": subject_name,
        "chapter_number": chapter_number,
        "medium": medium
    })

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Chapter number already exists for this subject"
        )

    chapter = {
        "class_id": class_id,
        "subject_name": subject_name,
        "chapter_number": chapter_number,
        "chapter_title": chapter_title,
        "medium": medium,
        "status": "active"
    }

    result = db.chapters.insert_one(chapter)

    return {
        "message": "Chapter added successfully",
        "chapter_id": str(result.inserted_id),
        "chapter": chapter
    }


# Get chapters by class and subject
@router.get("/classes/{class_id}/subjects/{subject_name}/chapters")
def get_chapters(
    class_id: int,
    subject_name: str,
    medium: str = "Tamil"
):

    if class_id < 1 or class_id > 12:
        raise HTTPException(
            status_code=400,
            detail="Class must be between 1 and 12"
        )

    if medium not in ["Tamil", "English"]:
        raise HTTPException(
            status_code=400,
            detail="Medium must be Tamil or English"
        )

    chapters = list(
        db.chapters.find(
            {
                "class_id": class_id,
                "subject_name": subject_name,
                "medium": medium,
                "status": "active"
            },
            {"_id": 0}
        ).sort("chapter_number", 1)
    )

    return {
        "class_id": class_id,
        "subject_name": subject_name,
        "medium": medium,
        "total_chapters": len(chapters),
        "chapters": chapters
    }
