from app.database.connection import db

COLLECTIONS = [
    "users",
    "classes",
    "subjects",
    "chapters",
    "study_materials",
    "questions",
    "quizzes",
    "quiz_results",
    "chat_history",
    "saved_notes",
    "student_progress",
    "admins",
    "feedback"
]

def initialize_collections():
    existing_collections = db.list_collection_names()

    for collection in COLLECTIONS:
        if collection not in existing_collections:
            db.create_collection(collection)

    return {
        "message": "EduGlow collections initialized successfully",
        "collections": db.list_collection_names()
    }