
import os
import uuid

from pathlib import Path
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile
)
from fastapi.responses import FileResponse

from app.database.connection import db
from app.dependencies import get_current_user


router = APIRouter(
    prefix="/pdf-materials",
    tags=["PDF Study Materials"]
)


# --------------------------------------------------
# PDF STORAGE CONFIGURATION
# --------------------------------------------------

PDF_FOLDER = Path(
    os.getenv(
        "PDF_STORAGE_PATH",
        str(
            Path(__file__).resolve().parents[2]
            / "uploads"
            / "pdfs"
        )
    )
)

PDF_FOLDER.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 50 * 1024 * 1024


# --------------------------------------------------
# ADMIN CHECK
# --------------------------------------------------

def check_admin(current_user: dict):

    if current_user.get("role") != "admin":

        raise HTTPException(
            status_code=403,
            detail="Only admins can perform this action"
        )


# --------------------------------------------------
# UPLOAD PDF
# --------------------------------------------------

@router.post("/upload")
async def upload_pdf(

    class_id: int = Form(..., ge=1, le=12),
    subject_name: str = Form(...),
    chapter_number: int = Form(..., ge=1),
    medium: str = Form(...),
    title: str = Form(...),
    file: UploadFile = File(...),

    current_user: dict = Depends(get_current_user)

):

    check_admin(current_user)

    if not file.filename or not file.filename.lower().endswith(".pdf"):

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    if file.content_type != "application/pdf":

        raise HTTPException(
            status_code=400,
            detail="Invalid PDF content type"
        )

    content = await file.read()

    if not content:

        raise HTTPException(
            status_code=400,
            detail="Uploaded PDF is empty"
        )

    if len(content) > MAX_FILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="PDF size must not exceed 50 MB"
        )

    if not content.startswith(b"%PDF-"):

        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid PDF"
        )

    stored_filename = f"{uuid.uuid4().hex}.pdf"

    file_path = PDF_FOLDER / stored_filename

    try:

        # Save PDF file
        with open(file_path, "wb") as pdf_file:

            pdf_file.write(content)

        # MongoDB record
        pdf_record = {

            "class_id": class_id,

            "subject_name": subject_name.strip(),

            "chapter_number": chapter_number,

            "medium": medium.strip(),

            "title": title.strip(),

            "original_filename": file.filename,

            "stored_filename": stored_filename,

            "file_size": len(content),

            "uploaded_by": str(current_user["_id"]),

            "created_at": datetime.now(timezone.utc),

            "status": "active"

        }

        result = db.pdf_materials.insert_one(pdf_record)

    except Exception as error:

        if file_path.exists():

            file_path.unlink()

        print("PDF upload error:", str(error))

        raise HTTPException(
            status_code=500,
            detail="PDF upload failed"
        )

    return {

        "message": "PDF uploaded successfully",

        "pdf_id": str(result.inserted_id),

        "title": title,

        "filename": file.filename,

        "file_size": len(content),

        "class_id": class_id,

        "subject": subject_name,

        "chapter_number": chapter_number,

        "medium": medium

    }


# --------------------------------------------------
# GET ALL PDF MATERIALS
# --------------------------------------------------

@router.get("/")
def get_pdf_materials(

    class_id: int | None = None,

    subject_name: str | None = None,

    chapter_number: int | None = None,

    medium: str | None = None,

    current_user: dict = Depends(get_current_user)

):

    query = {
        "status": "active"
    }

    if current_user.get("role") == "student":

        query["class_id"] = current_user["class_id"]

    elif class_id is not None:

        query["class_id"] = class_id

    if subject_name:

        query["subject_name"] = subject_name

    if chapter_number is not None:

        query["chapter_number"] = chapter_number

    if medium:

        query["medium"] = medium

    materials = list(
        db.pdf_materials.find(query).sort(
            "created_at",
            -1
        )
    )

    pdf_list = []

    for material in materials:

        pdf_list.append({

            "pdf_id": str(material["_id"]),

            "title": material["title"],

            "class_id": material["class_id"],

            "subject_name": material["subject_name"],

            "chapter_number": material["chapter_number"],

            "medium": material["medium"],

            "filename": material["original_filename"],

            "file_size": material["file_size"],

            "created_at": (

                material["created_at"].isoformat()

                if material.get("created_at")

                else None

            ),

            "download_url": (
                f"/pdf-materials/{material['_id']}/download"
            )

        })

    return {

        "message": "PDF materials loaded successfully",

        "total_pdfs": len(pdf_list),

        "materials": pdf_list

    }


# --------------------------------------------------
# DOWNLOAD / VIEW PDF
# --------------------------------------------------

@router.get("/{pdf_id}/download")
def download_pdf(

    pdf_id: str,

    current_user: dict = Depends(get_current_user)

):

    if not ObjectId.is_valid(pdf_id):

        raise HTTPException(
            status_code=400,
            detail="Invalid PDF ID"
        )

    material = db.pdf_materials.find_one({

        "_id": ObjectId(pdf_id),

        "status": "active"

    })

    if not material:

        raise HTTPException(
            status_code=404,
            detail="PDF material not found"
        )

    # Student class access check
    if (

        current_user.get("role") == "student"

        and material["class_id"] != current_user["class_id"]

    ):

        raise HTTPException(
            status_code=403,
            detail="You cannot access this PDF"
        )

    file_path = PDF_FOLDER / material["stored_filename"]

    # Check physical file
    if not file_path.is_file():

        print("PDF missing:", file_path)

        raise HTTPException(
            status_code=404,
            detail="PDF file is missing from storage. Please upload it again."
        )

    return FileResponse(

        path=file_path,

        media_type="application/pdf",

        filename=material["original_filename"],

        headers={
            "Content-Disposition": (
                f'inline; filename="{material["original_filename"]}"'
            )
        }

    )


# --------------------------------------------------
# DELETE PDF
# --------------------------------------------------

@router.delete("/{pdf_id}")
def delete_pdf(

    pdf_id: str,

    current_user: dict = Depends(get_current_user)

):

    check_admin(current_user)

    if not ObjectId.is_valid(pdf_id):

        raise HTTPException(
            status_code=400,
            detail="Invalid PDF ID"
        )

    material = db.pdf_materials.find_one({

        "_id": ObjectId(pdf_id),

        "status": "active"

    })

    if not material:

        raise HTTPException(
            status_code=404,
            detail="PDF material not found"
        )

    db.pdf_materials.update_one(

        {
            "_id": ObjectId(pdf_id)
        },

        {
            "$set": {

                "status": "deleted",

                "deleted_at": datetime.now(timezone.utc)

            }
        }

    )

    file_path = PDF_FOLDER / material["stored_filename"]

    if file_path.is_file():

        file_path.unlink()

    return {

        "message": "PDF deleted successfully",

        "pdf_id": pdf_id

    }
