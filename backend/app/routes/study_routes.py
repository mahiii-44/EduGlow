
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone
from bson import ObjectId

from app.database.connection import db

router = APIRouter(
    prefix="/study-materials",
    tags=["Study Materials"]
)


# Request model for adding study material
class StudyMaterialCreate(BaseModel):
    class_id: int = Field(..., ge=1, le=12)
    subject_name: str = Field(..., min_length=1)
    chapter_number: int = Field(..., ge=1)
    medium: str = "Tamil"
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=1)
    pdf_url: Optional[str] = None


# Request model for updating study material
class StudyMaterialUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=200)
    content: Optional[str] = None
    pdf_url: Optional[str] = None


# Add study material
@router.post("/")
def add_study_material(material: StudyMaterialCreate):

    if material.medium not in ["Tamil", "English"]:
        raise HTTPException(
            status_code=400,
            detail="Medium must be Tamil or English"
        )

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

    material_data = material.model_dump()

    material_data.update({
        "status": "active",
        "created_at": datetime.now(timezone.utc)
    })

    result = db.study_materials.insert_one(material_data)

    # Remove MongoDB ObjectId before returning JSON
    material_response = material_data.copy()
    material_response.pop("_id", None)

    material_response["created_at"] = (
        material_response["created_at"].isoformat()
    )

    return {
        "message": "Study material added successfully",
        "material_id": str(result.inserted_id),
        "material": material_response
    }


# Get study materials by class, subject and chapter
@router.get("/")
def get_study_materials(
    class_id: int,
    subject_name: str,
    chapter_number: int,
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
            detail="Invalid chapter number"
        )

    if medium not in ["Tamil", "English"]:
        raise HTTPException(
            status_code=400,
            detail="Medium must be Tamil or English"
        )

    materials = list(
        db.study_materials.find(
            {
                "class_id": class_id,
                "subject_name": subject_name,
                "chapter_number": chapter_number,
                "medium": medium,
                "status": "active"
            },
            {"_id": 0}
        ).sort("created_at", -1)
    )

    for item in materials:
        if isinstance(item.get("created_at"), datetime):
            item["created_at"] = item["created_at"].isoformat()

    return {
        "class_id": class_id,
        "subject_name": subject_name,
        "chapter_number": chapter_number,
        "medium": medium,
        "total_materials": len(materials),
        "materials": materials
    }


# Update study material
@router.put("/{material_id}")
def update_study_material(
    material_id: str,
    material: StudyMaterialUpdate
):

    if not ObjectId.is_valid(material_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid material ID"
        )

    update_data = material.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No update data provided"
        )

    update_data["updated_at"] = datetime.now(timezone.utc)

    result = db.study_materials.update_one(
        {
            "_id": ObjectId(material_id),
            "status": "active"
        },
        {
            "$set": update_data
        }
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Study material not found"
        )

    return {
        "message": "Study material updated successfully"
    }


# Delete study material (soft delete)
@router.delete("/{material_id}")
def delete_study_material(material_id: str):

    if not ObjectId.is_valid(material_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid material ID"
        )

    result = db.study_materials.update_one(
        {
            "_id": ObjectId(material_id),
            "status": "active"
        },
        {
            "$set": {
                "status": "deleted"
            }
        }
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Study material not found"
        )

    return {
        "message": "Study material deleted successfully"
    }
