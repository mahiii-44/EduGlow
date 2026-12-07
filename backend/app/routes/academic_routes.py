
from fastapi import APIRouter, HTTPException
from app.database.connection import db


router = APIRouter(
    prefix="/academic",
    tags=["Academic Management"]
)


# --------------------------------------------------
# SUBJECT CATALOGUE - CLASSES 1 TO 12
# --------------------------------------------------

SUBJECTS_BY_CLASS = {
    1: ["Tamil", "English", "Mathematics", "Environmental Science"],
    2: ["Tamil", "English", "Mathematics", "Environmental Science"],

    3: ["Tamil", "English", "Mathematics", "Science", "Social Science"],
    4: ["Tamil", "English", "Mathematics", "Science", "Social Science"],
    5: ["Tamil", "English", "Mathematics", "Science", "Social Science"],
    6: ["Tamil", "English", "Mathematics", "Science", "Social Science"],
    7: ["Tamil", "English", "Mathematics", "Science", "Social Science"],
    8: ["Tamil", "English", "Mathematics", "Science", "Social Science"],
    9: ["Tamil", "English", "Mathematics", "Science", "Social Science"],
    10: ["Tamil", "English", "Mathematics", "Science", "Social Science"],

    11: [
        "Tamil", "English", "Mathematics", "Physics", "Chemistry",
        "Botany", "Zoology", "Biology", "Computer Science",
        "Computer Applications", "Commerce", "Accountancy",
        "Economics", "Business Mathematics", "Statistics",
        "History", "Geography", "Political Science", "Sociology"
    ],

    12: [
        "Tamil", "English", "Mathematics", "Physics", "Chemistry",
        "Botany", "Zoology", "Biology", "Computer Science",
        "Computer Applications", "Commerce", "Accountancy",
        "Economics", "Business Mathematics", "Statistics",
        "History", "Geography", "Political Science", "Sociology"
    ]
}

MEDIUMS = ["Tamil", "English"]


# --------------------------------------------------
# HELPER: GET FIELD FROM CHUNK OR METADATA
# --------------------------------------------------

def get_chunk_value(chunk, metadata, field, alternate=None, default=None):

    value = chunk.get(field)

    if value is None and alternate:
        value = chunk.get(alternate)

    if value is None:
        value = metadata.get(field)

    if value is None and alternate:
        value = metadata.get(alternate)

    if value is None:
        value = default

    return value


# --------------------------------------------------
# HELPER: SYNC CHAPTERS FROM INDEXED TEXTBOOKS
# --------------------------------------------------

def sync_textbook_chapters():

    total_added = 0
    total_updated = 0
    total_skipped = 0

    # Avoid processing the same chapter repeatedly
    processed_chapters = set()

    chunks = db.textbook_chunks.find({
        "status": "active"
    })

    for chunk in chunks:

        metadata = chunk.get("metadata") or {}

        class_id = get_chunk_value(
            chunk, metadata, "class_id"
        )

        subject_name = get_chunk_value(
            chunk, metadata, "subject_name"
        )

        chapter_number = get_chunk_value(
            chunk, metadata, "chapter_number"
        )

        chapter_title = get_chunk_value(
            chunk,
            metadata,
            "chapter_title",
            alternate="chapter_name"
        )

        medium = get_chunk_value(
            chunk, metadata, "medium", default="Tamil"
        )

        # Validate required values
        if not all([
            class_id,
            subject_name,
            chapter_number,
            chapter_title
        ]):
            total_skipped += 1
            continue

        try:
            class_id = int(class_id)
            chapter_number = int(chapter_number)
        except (ValueError, TypeError):
            total_skipped += 1
            continue

        if class_id < 1 or class_id > 12:
            total_skipped += 1
            continue

        if chapter_number < 1:
            total_skipped += 1
            continue

        if not isinstance(subject_name, str):
            total_skipped += 1
            continue

        if not isinstance(chapter_title, str):
            total_skipped += 1
            continue

        subject_name = subject_name.strip()
        chapter_title = chapter_title.strip()

        if not subject_name or not chapter_title:
            total_skipped += 1
            continue

        if medium not in MEDIUMS:
            medium = "Tamil"

        # Process each chapter only once
        chapter_key = (
            class_id,
            subject_name,
            chapter_number,
            medium
        )

        if chapter_key in processed_chapters:
            continue

        processed_chapters.add(chapter_key)

        # Ensure subject exists
        subject = db.subjects.find_one({
            "class_id": class_id,
            "subject_name": subject_name,
            "medium": medium
        })

        if not subject:
            db.subjects.update_one(
                {
                    "class_id": class_id,
                    "subject_name": subject_name,
                    "medium": medium
                },
                {
                    "$set": {
                        "class_id": class_id,
                        "subject_name": subject_name,
                        "medium": medium,
                        "status": "active"
                    }
                },
                upsert=True
            )

        chapter_data = {
            "class_id": class_id,
            "subject_name": subject_name,
            "chapter_number": chapter_number,
            "chapter_title": chapter_title,
            "medium": medium,
            "status": "active"
        }

        existing = db.chapters.find_one({
            "class_id": class_id,
            "subject_name": subject_name,
            "chapter_number": chapter_number,
            "medium": medium
        })

        if existing:

            result = db.chapters.update_one(
                {"_id": existing["_id"]},
                {"$set": chapter_data}
            )

            if result.modified_count:
                total_updated += 1

        else:

            db.chapters.insert_one(chapter_data)
            total_added += 1

    return {
        "chapters_added": total_added,
        "chapters_updated": total_updated,
        "chunks_skipped": total_skipped
    }


# --------------------------------------------------
# HELPER: INITIALIZE ALL CLASSES AND SUBJECTS
# --------------------------------------------------

def initialize_academic_data():

    total_classes = 0
    total_subjects = 0

    for class_id in range(1, 13):

        class_data = {
            "class_id": class_id,
            "class_name": f"Class {class_id}",
            "mediums": MEDIUMS,
            "status": "active"
        }

        db.classes.update_one(
            {"class_id": class_id},
            {"$set": class_data},
            upsert=True
        )

        total_classes += 1

        for medium in MEDIUMS:

            for subject_name in SUBJECTS_BY_CLASS[class_id]:

                subject_data = {
                    "class_id": class_id,
                    "subject_name": subject_name,
                    "medium": medium,
                    "status": "active"
                }

                db.subjects.update_one(
                    {
                        "class_id": class_id,
                        "subject_name": subject_name,
                        "medium": medium
                    },
                    {"$set": subject_data},
                    upsert=True
                )

                total_subjects += 1

    return {
        "total_classes": total_classes,
        "total_subject_records": total_subjects
    }


# --------------------------------------------------
# INITIALIZE ALL CLASSES, SUBJECTS AND SYNC CHAPTERS
# --------------------------------------------------

@router.post("/initialize-all")
def initialize_all():

    try:

        result = initialize_academic_data()
        chapter_result = sync_textbook_chapters()

        return {
            "message": "Academic data initialized successfully",
            "total_classes": result["total_classes"],
            "total_subject_records": result["total_subject_records"],
            "chapter_sync": chapter_result,
            "mediums": MEDIUMS,
            "status": "success"
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Academic initialization failed: {str(e)}"
        )


# --------------------------------------------------
# INITIALIZE CLASSES ONLY
# --------------------------------------------------

@router.post("/initialize-classes")
def initialize_classes():

    classes = []

    for class_id in range(1, 13):

        class_data = {
            "class_id": class_id,
            "class_name": f"Class {class_id}",
            "mediums": MEDIUMS,
            "status": "active"
        }

        db.classes.update_one(
            {"class_id": class_id},
            {"$set": class_data},
            upsert=True
        )

        classes.append(class_data)

    return {
        "message": "Classes initialized successfully",
        "total_classes": len(classes),
        "classes": classes
    }


# --------------------------------------------------
# GET ALL CLASSES
# --------------------------------------------------

@router.get("/classes")
def get_classes():

    classes = list(
        db.classes.find(
            {"status": "active"},
            {"_id": 0}
        ).sort("class_id", 1)
    )

    return {
        "total_classes": len(classes),
        "classes": classes
    }


# --------------------------------------------------
# ADD SINGLE SUBJECT
# --------------------------------------------------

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

    if medium not in MEDIUMS:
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
        "medium": medium,
        "status": "active"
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


# --------------------------------------------------
# GET SUBJECTS BY CLASS AND MEDIUM
# --------------------------------------------------

@router.get("/classes/{class_id}/subjects")
def get_subjects(
    class_id: int,
    medium: str = "Tamil"
):

    if class_id < 1 or class_id > 12:
        raise HTTPException(
            status_code=400,
            detail="Class must be between 1 and 12"
        )

    if medium not in MEDIUMS:
        raise HTTPException(
            status_code=400,
            detail="Medium must be Tamil or English"
        )

    subjects = list(
        db.subjects.find(
            {
                "class_id": class_id,
                "medium": medium,
                "status": "active"
            },
            {"_id": 0}
        ).sort("subject_name", 1)
    )

    return {
        "class_id": class_id,
        "medium": medium,
        "total_subjects": len(subjects),
        "subjects": subjects
    }


# --------------------------------------------------
# ADD CHAPTER
# --------------------------------------------------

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

    if medium not in MEDIUMS:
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


# --------------------------------------------------
# GET CHAPTERS BY CLASS AND SUBJECT
# --------------------------------------------------

@router.get(
    "/classes/{class_id}/subjects/{subject_name}/chapters"
)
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

    if medium not in MEDIUMS:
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


# --------------------------------------------------
# MANUAL SYNC CHAPTERS FROM TEXTBOOKS
# --------------------------------------------------

@router.post("/sync-chapters-from-textbooks")
def sync_chapters_from_textbooks():

    try:

        result = sync_textbook_chapters()

        return {
            "message": "Textbook chapter synchronization completed",
            **result,
            "status": "success"
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Chapter synchronization failed: {str(e)}"
        )
