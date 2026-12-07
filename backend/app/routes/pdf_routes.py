import uuid
import logging
import traceback
import requests

from io import BytesIO
from datetime import datetime, timezone
from urllib.parse import quote

import cloudinary.uploader

from bson import ObjectId
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile
)
from fastapi.responses import Response

from app.database.connection import db
from app.dependencies import get_current_user


logger = logging.getLogger("eduglow.pdf")

router = APIRouter(
    prefix="/pdf-materials",
    tags=["PDF Study Materials"]
)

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
# GET PDF AND CHECK ACCESS
# --------------------------------------------------

def get_pdf_with_access(pdf_id: str, current_user: dict):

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

    if (
        current_user.get("role") == "student"
        and material.get("class_id") != current_user.get("class_id")
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot access this PDF"
        )

    cloudinary_url = material.get("cloudinary_url")

    if not cloudinary_url:
        raise HTTPException(
            status_code=404,
            detail="PDF file URL not found. Please upload it again."
        )

    return material


# --------------------------------------------------
# UPLOAD PDF TO CLOUDINARY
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

    public_id = uuid.uuid4().hex
    cloudinary_result = None

    try:
        logger.info("Starting Cloudinary PDF upload")

        cloudinary_result = cloudinary.uploader.upload(
            BytesIO(content),
            resource_type="raw",
            folder="eduglow/pdfs",
            public_id=public_id,
            overwrite=False,
            use_filename=False,
            unique_filename=False
        )

        cloudinary_url = cloudinary_result.get("secure_url")

        if not cloudinary_url:
            raise RuntimeError(
                "Cloudinary did not return a secure URL"
            )

        pdf_record = {
            "class_id": class_id,
            "subject_name": subject_name.strip(),
            "chapter_number": chapter_number,
            "medium": medium.strip(),
            "title": title.strip(),
            "original_filename": file.filename,
            "file_size": len(content),
            "cloudinary_public_id": cloudinary_result["public_id"],
            "cloudinary_url": cloudinary_url,
            "cloudinary_resource_type": "raw",
            "uploaded_by": str(current_user["_id"]),
            "created_at": datetime.now(timezone.utc),
            "status": "active"
        }

        result = db.pdf_materials.insert_one(pdf_record)

        logger.info(
            "PDF metadata saved: %s",
            result.inserted_id
        )

    except Exception as error:

        logger.error(
            "PDF upload error: %s",
            str(error)
        )
        logger.error(traceback.format_exc())

        if cloudinary_result:
            try:
                cloudinary.uploader.destroy(
                    cloudinary_result["public_id"],
                    resource_type="raw",
                    invalidate=True
                )
            except Exception as cleanup_error:
                logger.error(
                    "Cloudinary cleanup failed: %s",
                    str(cleanup_error)
                )

        raise HTTPException(
            status_code=500,
            detail="PDF upload failed. Please check server logs."
        )

    finally:
        await file.close()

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
        pdf_id = str(material["_id"])

        pdf_list.append({
            "pdf_id": pdf_id,
            "title": material.get("title", ""),
            "class_id": material.get("class_id"),
            "subject_name": material.get("subject_name"),
            "chapter_number": material.get("chapter_number"),
            "medium": material.get("medium"),
            "filename": material.get("original_filename"),
            "file_size": material.get("file_size"),
            "created_at": (
                material["created_at"].isoformat()
                if material.get("created_at")
                else None
            ),
            "download_url": f"/pdf-materials/{pdf_id}/download",
            "view_url": f"/pdf-materials/{pdf_id}/view"
        })

    return {
        "message": "PDF materials loaded successfully",
        "total_pdfs": len(pdf_list),
        "materials": pdf_list
    }


# --------------------------------------------------
# GET CLOUDINARY URL FOR MOBILE / BROWSER VIEWING
# --------------------------------------------------

@router.get("/{pdf_id}/view-url")
def get_pdf_view_url(
    pdf_id: str,
    current_user: dict = Depends(get_current_user)
):

    material = get_pdf_with_access(
        pdf_id,
        current_user
    )

    logger.info(
        "PDF view URL requested: %s",
        material.get("title")
    )

    return {
        "url": material["cloudinary_url"],
        "title": material.get("title", "Study Material")
    }


# --------------------------------------------------
# VIEW PDF INLINE THROUGH BACKEND (MOBILE + DESKTOP)
# --------------------------------------------------

@router.get("/{pdf_id}/view")
def view_pdf(
    pdf_id: str,
    current_user: dict = Depends(get_current_user)
):
    material = get_pdf_with_access(
        pdf_id,
        current_user
    )

    try:
        logger.info(
            "Viewing PDF from Cloudinary: %s",
            material.get("title")
        )

        cloudinary_response = requests.get(
            material["cloudinary_url"],
            timeout=(10, 90)
        )
        cloudinary_response.raise_for_status()

        pdf_content = cloudinary_response.content

        if not pdf_content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=502,
                detail="Cloudinary did not return a valid PDF file"
            )

        filename = (
            material.get("original_filename")
            or "eduglow-study-material.pdf"
        )
        filename = (
            filename
            .replace('"', "")
            .replace("\\", "")
            .replace("\r", "")
            .replace("\n", "")
        )

        safe_ascii_filename = (
            filename.encode("ascii", "ignore")
            .decode("ascii")
            .replace("\\", "")
        )
        encoded_filename = quote(filename)

        return Response(
            content=pdf_content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'inline; filename="{safe_ascii_filename}"; '
                    f"filename*=UTF-8''{encoded_filename}"
                ),
                "Content-Length": str(len(pdf_content)),
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff"
            }
        )

    except requests.RequestException as error:
        logger.error(
            "Cloudinary PDF viewing failed: %s",
            str(error)
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve PDF from Cloudinary"
        )


# --------------------------------------------------
# DOWNLOAD PDF THROUGH BACKEND
# --------------------------------------------------

@router.get("/{pdf_id}/download")
def download_pdf(
    pdf_id: str,
    current_user: dict = Depends(get_current_user)
):

    material = get_pdf_with_access(
        pdf_id,
        current_user
    )

    try:
        logger.info(
            "Downloading PDF from Cloudinary: %s",
            material.get("title")
        )

        cloudinary_response = requests.get(
            material["cloudinary_url"],
            timeout=(10, 90)
        )

        cloudinary_response.raise_for_status()

        pdf_content = cloudinary_response.content

        if not pdf_content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=502,
                detail="Cloudinary did not return a valid PDF file"
            )

        filename = (
            material.get("original_filename")
            or "eduglow-study-material.pdf"
        )

        filename = (
            filename
            .replace('"', "")
            .replace("\r", "")
            .replace("\n", "")
        )

        # ASCII fallback plus UTF-8 filename support
        safe_ascii_filename = (
            filename.encode("ascii", "ignore")
            .decode("ascii")
            .replace("\\", "")
        )

        encoded_filename = quote(filename)

        return Response(
            content=pdf_content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{safe_ascii_filename}"; '
                    f"filename*=UTF-8''{encoded_filename}"
                ),
                "Content-Length": str(len(pdf_content)),
                "Cache-Control": "private, no-store"
            }
        )

    except requests.RequestException as error:
        logger.error(
            "Cloudinary PDF retrieval failed: %s",
            str(error)
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve PDF from Cloudinary"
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

    public_id = material.get("cloudinary_public_id")

    if public_id:
        try:
            resource_type = material.get(
                "cloudinary_resource_type",
                "raw"
            )

            delete_result = cloudinary.uploader.destroy(
                public_id,
                resource_type=resource_type,
                invalidate=True
            )

            if delete_result.get("result") not in [
                "ok",
                "not found"
            ]:
                raise RuntimeError(
                    f"Cloudinary deletion failed: {delete_result}"
                )

        except Exception as error:
            logger.error(
                "Cloudinary delete error: %s",
                str(error)
            )

            raise HTTPException(
                status_code=500,
                detail="Could not delete PDF from Cloudinary"
            )

    db.pdf_materials.update_one(
        {"_id": ObjectId(pdf_id)},
        {
            "$set": {
                "status": "deleted",
                "deleted_at": datetime.now(timezone.utc)
            }
        }
    )

    return {
        "message": "PDF deleted successfully",
        "pdf_id": pdf_id
    }