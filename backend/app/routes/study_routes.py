
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone
from bson import ObjectId

from app.database.connection import db
from app.dependencies import get_current_user

router = APIRouter(
    prefix="/study-materials",
    tags=["Study Materials"]
)


def require_admin(user: dict = Depends(get_current_user)):
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


class StudyMaterialCreate(BaseModel):
    class_id: int = Field(..., ge=1, le=12)
    subject_name: str = Field(..., min_length=1)
    chapter_number: int = Field(..., ge=1)
    medium: str = "Tamil"
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=1)
    pdf_url: Optional[str] = None


class StudyMaterialUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=200)
    content: Optional[str] = None
    pdf_url: Optional[str] = None


def serialize_material(item):
    return {
        "material_id": str(item["_id"]),
        "class_id": item.get("class_id"),
        "subject_name": item.get("subject_name"),
        "chapter_number": item.get("chapter_number"),
        "medium": item.get("medium"),
        "title": item.get("title"),
        "content": item.get("content"),
        "pdf_url": item.get("pdf_url"),
        "created_at": item["created_at"].isoformat()
        if item.get("created_at") else None
    }


@router.get("/admin/all")
def get_all_materials(admin: dict = Depends(require_admin)):
    items = list(
        db.study_materials.find({"status": "active"}).sort("created_at", -1)
    )
    return {
        "total_materials": len(items),
        "materials": [serialize_material(item) for item in items]
    }


@router.post("/")
def add_study_material(
    material: StudyMaterialCreate,
    admin: dict = Depends(require_admin)
):
    if material.medium not in ["Tamil", "English"]:
        raise HTTPException(status_code=400, detail="Invalid medium")

    chapter = db.chapters.find_one({
        "class_id": material.class_id,
        "subject_name": material.subject_name,
        "chapter_number": material.chapter_number,
        "medium": material.medium,
        "status": "active"
    })

    if not chapter:
        raise HTTPException(
            status_code=404,
            detail="Chapter not found. Add the chapter first."
        )

    data = material.model_dump()
    data.update({
        "status": "active",
        "created_at": datetime.now(timezone.utc),
        "created_by": str(admin["_id"])
    })

    result = db.study_materials.insert_one(data)

    return {
        "message": "Study material added successfully",
        "material_id": str(result.inserted_id)
    }


@router.get("/")
def get_study_materials(
    class_id: int,
    subject_name: str,
    chapter_number: int,
    medium: str = "Tamil"
):
    if not 1 <= class_id <= 12 or chapter_number < 1:
        raise HTTPException(status_code=400, detail="Invalid class or chapter")

    if medium not in ["Tamil", "English"]:
        raise HTTPException(status_code=400, detail="Invalid medium")

    items = list(db.study_materials.find({
        "class_id": class_id,
        "subject_name": subject_name,
        "chapter_number": chapter_number,
        "medium": medium,
        "status": "active"
    }).sort("created_at", -1))

    return {
        "total_materials": len(items),
        "materials": [serialize_material(item) for item in items]
    }


@router.put("/{material_id}")
def update_study_material(
    material_id: str,
    material: StudyMaterialUpdate,
    admin: dict = Depends(require_admin)
):
    if not ObjectId.is_valid(material_id):
        raise HTTPException(status_code=400, detail="Invalid material ID")

    data = material.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(status_code=400, detail="No update data provided")

    data["updated_at"] = datetime.now(timezone.utc)

    result = db.study_materials.update_one(
        {"_id": ObjectId(material_id), "status": "active"},
        {"$set": data}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Material not found")

    return {"message": "Study material updated successfully"}


@router.delete("/{material_id}")
def delete_study_material(
    material_id: str,
    admin: dict = Depends(require_admin)
):
    if not ObjectId.is_valid(material_id):
        raise HTTPException(status_code=400, detail="Invalid material ID")

    result = db.study_materials.update_one(
        {"_id": ObjectId(material_id), "status": "active"},
        {"$set": {
            "status": "deleted",
            "deleted_at": datetime.now(timezone.utc)
        }}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Material not found")

    return {"message": "Study material deleted successfully"}
