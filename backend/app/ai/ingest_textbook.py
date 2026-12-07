
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import pymupdf

from app.ai.pdf_extractor import extract_text_from_pdf
from app.ai.text_chunker import split_text_into_chunks
from app.database.connection import db


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PDF_DIR = Path(__file__).resolve().parents[2] / "uploads" / "pdfs"

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

COLLECTION = db["textbook_chunks"]


# --------------------------------------------------
# REGISTER TEXTBOOKS HERE
# --------------------------------------------------
# Add each PDF with its correct class, subject and medium.
# Page ranges below refer to PDF page numbers (1-based).
# Chapter titles must match the textbook.

TEXTBOOKS = [
    {
        "pdf": "class-10-mathematics-tamil-medium-compressed.pdf",
        "class_id": 10,
        "subject": "Mathematics",
        "medium": "Tamil",
        "page_offset": 6,
        "chapters": [
            {"number": 1, "title": "உறவுகளும் சார்புகளும்", "start": 7, "end": 42},
            {"number": 2, "title": "எண்களும் தொடர்வரிசைகளும்", "start": 43, "end": 91},
            {"number": 3, "title": "இயற்கணிதம்", "start": 92, "end": 170},
            {"number": 4, "title": "வடிவியல்", "start": 171, "end": 215},
            {"number": 5, "title": "ஆயத்தொலை வடிவியல்", "start": 216, "end": 252},
            {"number": 6, "title": "முக்கோணவியல்", "start": 253, "end": 282},
            {"number": 7, "title": "அளவியல்", "start": 283, "end": 314},
            {"number": 8, "title": "புள்ளியியலும் நிகழ்தகவும்", "start": 315, "end": 352},
        ]
    },

    # Add more verified textbooks here.
]


# --------------------------------------------------
# VALIDATE TEXTBOOK
# --------------------------------------------------

def validate_textbook(book):

    pdf_path = PDF_DIR / book["pdf"]

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    with pymupdf.open(pdf_path) as pdf:
        total_pages = len(pdf)

    chapters = book["chapters"]

    if not chapters:
        raise ValueError(f"No chapters configured for {book['pdf']}")

    for chapter in chapters:

        if chapter["start"] < 1:
            raise ValueError("PDF page numbers must start at 1.")

        if chapter["start"] > chapter["end"]:
            raise ValueError("Invalid chapter page range.")

        if chapter["end"] > total_pages:
            raise ValueError(
                f"Chapter {chapter['number']} exceeds PDF page count."
            )

    return pdf_path, total_pages


# --------------------------------------------------
# PREPARE CHUNKS
# --------------------------------------------------

def prepare_textbook(book):

    pdf_path, total_pages = validate_textbook(book)

    batch_id = str(uuid4())
    now = datetime.now(timezone.utc)

    documents = []
    reports = []

    print(f"\nProcessing: {book['pdf']}")
    print(f"Class: {book['class_id']}")
    print(f"Subject: {book['subject']}")
    print(f"Medium: {book['medium']}")
    print(f"PDF pages: {total_pages}")

    for chapter in book["chapters"]:

        start = chapter["start"]
        end = chapter["end"]

        result = extract_text_from_pdf(
            str(pdf_path),
            start_page=start,
            end_page=end
        )

        expected_pages = end - start + 1

        if result["extracted_pages"] != expected_pages:
            raise RuntimeError(
                f"Extraction incomplete in {book['pdf']}, "
                f"chapter {chapter['number']}"
            )

        if result["failed_ocr_pages"]:
            raise RuntimeError(
                f"OCR failed: {result['failed_ocr_pages']}"
            )

        chunk_index = 0

        for page in result["pages"]:

            pdf_page = page["page_number"]

            chunks = split_text_into_chunks(
                page["text"],
                chunk_size=CHUNK_SIZE,
                overlap=CHUNK_OVERLAP
            )

            for chunk in chunks:

                if not chunk.strip():
                    continue

                documents.append({
                    "class_id": book["class_id"],
                    "subject_name": book["subject"],
                    "medium": book["medium"],
                    "source_file": book["pdf"],
                    "chapter_number": chapter["number"],
                    "chapter_title": chapter["title"],
                    "page_number": pdf_page,
                    "printed_page_number": (
                        pdf_page - book.get("page_offset", 0)
                    ),
                    "chunk_index": chunk_index,
                    "text": chunk,
                    "text_length": len(chunk),
                    "used_ocr": page["used_ocr"],
                    "ocr_failed": page["ocr_failed"],
                    "has_ocr_errors": page["has_ocr_errors"],
                    "ingestion_batch_id": batch_id,
                    "status": "active",
                    "created_at": now
                })

                chunk_index += 1

        if chunk_index == 0:
            raise RuntimeError(
                f"No chunks generated for chapter {chapter['number']}"
            )

        reports.append({
            "chapter_number": chapter["number"],
            "chapter_title": chapter["title"],
            "chunks": chunk_index
        })

        print(
            f"Chapter {chapter['number']}: "
            f"{chapter['title']} - {chunk_index} chunks"
        )

    if not documents:
        raise RuntimeError("No textbook content extracted.")

    return documents, reports, batch_id


# --------------------------------------------------
# SAFE REPLACEMENT
# --------------------------------------------------

def save_textbook(book):

    documents, reports, batch_id = prepare_textbook(book)

    query = {
        "class_id": book["class_id"],
        "subject_name": book["subject"],
        "medium": book["medium"],
        "source_file": book["pdf"],
        "status": "active"
    }

    # Keep old chunks until new batch is verified.
    try:

        result = COLLECTION.insert_many(documents, ordered=True)

        inserted_count = COLLECTION.count_documents({
            "ingestion_batch_id": batch_id,
            "status": "active"
        })

        if inserted_count != len(documents):
            raise RuntimeError("Inserted chunk verification failed.")

        # Delete previous chunks from this same textbook only.
        COLLECTION.delete_many({
            **query,
            "ingestion_batch_id": {"$ne": batch_id}
        })

    except Exception:
        COLLECTION.delete_many({
            "ingestion_batch_id": batch_id
        })
        raise

    # Sync chapter catalogue.
    for chapter in book["chapters"]:

        db.chapters.update_one(
            {
                "class_id": book["class_id"],
                "subject_name": book["subject"],
                "medium": book["medium"],
                "chapter_number": chapter["number"]
            },
            {
                "$set": {
                    "class_id": book["class_id"],
                    "subject_name": book["subject"],
                    "medium": book["medium"],
                    "chapter_number": chapter["number"],
                    "chapter_title": chapter["title"],
                    "status": "active"
                }
            },
            upsert=True
        )

    return {
        "pdf": book["pdf"],
        "class_id": book["class_id"],
        "subject": book["subject"],
        "medium": book["medium"],
        "chapters": len(reports),
        "chunks": len(result.inserted_ids),
        "batch_id": batch_id
    }


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def ingest_all_textbooks():

    if not TEXTBOOKS:
        raise RuntimeError("No textbooks configured.")

    total_books = 0
    total_chunks = 0

    for book in TEXTBOOKS:

        report = save_textbook(book)

        total_books += 1
        total_chunks += report["chunks"]

        print("\nSUCCESS:", report)

    print("\n================================")
    print("EDUGLOW BULK INGESTION COMPLETE")
    print("================================")
    print("Textbooks:", total_books)
    print("Chunks:", total_chunks)


if __name__ == "__main__":
    ingest_all_textbooks()
