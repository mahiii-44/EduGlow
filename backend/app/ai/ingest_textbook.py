
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from app.ai.pdf_extractor import extract_text_from_pdf
from app.ai.text_chunker import split_text_into_chunks
from app.database.connection import db


# --------------------------------------------------
# PDF CONFIGURATION
# --------------------------------------------------

PDF_NAME = "class-10-mathematics-tamil-medium-compressed.pdf"

PDF_PATH = (
    Path(__file__).resolve().parents[2]
    / "uploads"
    / "pdfs"
    / PDF_NAME
)

CLASS_ID = 10
SUBJECT_NAME = "Mathematics"
MEDIUM = "Tamil"

# PDF page = Printed textbook page + 6
PRINTED_PAGE_OFFSET = 6

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


# --------------------------------------------------
# CHAPTER CONFIGURATION
# --------------------------------------------------

CHAPTERS = [
    {
        "chapter_number": 1,
        "chapter_title": "உறவுகளும் சார்புகளும்",
        "start_page": 7,
        "end_page": 42
    },
    {
        "chapter_number": 2,
        "chapter_title": "எண்களும் தொடர்வரிசைகளும்",
        "start_page": 43,
        "end_page": 91
    },
    {
        "chapter_number": 3,
        "chapter_title": "இயற்கணிதம்",
        "start_page": 92,
        "end_page": 170
    },
    {
        "chapter_number": 4,
        "chapter_title": "வடிவியல்",
        "start_page": 171,
        "end_page": 215
    },
    {
        "chapter_number": 5,
        "chapter_title": "ஆயத்தொலை வடிவியல்",
        "start_page": 216,
        "end_page": 252
    },
    {
        "chapter_number": 6,
        "chapter_title": "முக்கோணவியல்",
        "start_page": 253,
        "end_page": 282
    },
    {
        "chapter_number": 7,
        "chapter_title": "அளவியல்",
        "start_page": 283,
        "end_page": 314
    },
    {
        "chapter_number": 8,
        "chapter_title": "புள்ளியியலும் நிகழ்தகவும்",
        "start_page": 315,
        "end_page": 352
    }
]


# --------------------------------------------------
# STEP 1: VALIDATE PDF
# --------------------------------------------------

def validate_pdf():

    if not PDF_PATH.exists():
        raise FileNotFoundError(
            f"Textbook PDF not found: {PDF_PATH}"
        )

    import pymupdf

    with pymupdf.open(PDF_PATH) as pdf:

        total_pages = len(pdf)

    print("\nPDF:", PDF_NAME)
    print("Total PDF pages:", total_pages)

    for chapter in CHAPTERS:

        if chapter["end_page"] > total_pages:
            raise ValueError(
                f"Chapter {chapter['chapter_number']} "
                "page range exceeds PDF page count."
            )

        if chapter["start_page"] > chapter["end_page"]:
            raise ValueError(
                f"Invalid page range for Chapter "
                f"{chapter['chapter_number']}."
            )

    return total_pages


# --------------------------------------------------
# STEP 2: EXTRACT AND PREPARE ALL CHAPTERS
# --------------------------------------------------

def prepare_all_chapters():

    all_documents = []
    chapter_reports = []

    batch_id = str(uuid4())
    ingestion_time = datetime.now(timezone.utc)

    print("\nStarting 8-chapter textbook ingestion...")

    for chapter in CHAPTERS:

        chapter_number = chapter["chapter_number"]
        chapter_title = chapter["chapter_title"]

        start_page = chapter["start_page"]
        end_page = chapter["end_page"]

        expected_pages = end_page - start_page + 1

        print("\n-----------------------------------")
        print(f"Chapter {chapter_number}: {chapter_title}")
        print(f"PDF pages: {start_page} to {end_page}")
        print("-----------------------------------")

        # Extract chapter pages
        result = extract_text_from_pdf(
            str(PDF_PATH),
            start_page=start_page,
            end_page=end_page
        )

        # Validate extracted page count
        if result["extracted_pages"] != expected_pages:

            raise RuntimeError(
                f"Chapter {chapter_number}: Expected "
                f"{expected_pages} pages but extracted "
                f"{result['extracted_pages']}. "
                "Database was not modified."
            )

        # Validate OCR failures
        if result["failed_ocr_pages"]:

            raise RuntimeError(
                f"Chapter {chapter_number}: OCR failed on "
                f"pages {result['failed_ocr_pages']}. "
                "Database was not modified."
            )

        # Validate page numbers
        extracted_page_numbers = {
            page["page_number"]
            for page in result["pages"]
        }

        expected_page_numbers = set(
            range(start_page, end_page + 1)
        )

        if extracted_page_numbers != expected_page_numbers:

            raise RuntimeError(
                f"Chapter {chapter_number}: Missing PDF pages. "
                "Database was not modified."
            )

        chapter_chunk_count = 0

        # Prepare chunks
        for page in result["pages"]:

            pdf_page_number = page["page_number"]

            printed_page_number = (
                pdf_page_number - PRINTED_PAGE_OFFSET
            )

            chunks = split_text_into_chunks(
                page["text"],
                chunk_size=CHUNK_SIZE,
                overlap=CHUNK_OVERLAP
            )

            for chunk in chunks:

                if not chunk.strip():
                    continue

                document = {

                    "class_id": CLASS_ID,
                    "subject_name": SUBJECT_NAME,
                    "medium": MEDIUM,

                    "source_file": PDF_NAME,

                    "chapter_number": chapter_number,
                    "chapter_title": chapter_title,

                    "page_number": pdf_page_number,
                    "printed_page_number": printed_page_number,

                    "chunk_index": chapter_chunk_count,

                    "text": chunk,
                    "text_length": len(chunk),

                    "used_ocr": page["used_ocr"],
                    "ocr_failed": page["ocr_failed"],
                    "has_ocr_errors": page["has_ocr_errors"],

                    "ingestion_batch_id": batch_id,

                    "status": "active",
                    "created_at": ingestion_time
                }

                all_documents.append(document)

                chapter_chunk_count += 1

        if chapter_chunk_count == 0:

            raise RuntimeError(
                f"Chapter {chapter_number} produced no chunks. "
                "Database was not modified."
            )

        chapter_reports.append({

            "chapter_number": chapter_number,
            "chapter_title": chapter_title,
            "start_page": start_page,
            "end_page": end_page,
            "extracted_pages": result["extracted_pages"],
            "ocr_pages": len(result["ocr_pages"]),
            "chunks": chapter_chunk_count

        })

        print("Pages extracted:", result["extracted_pages"])
        print("OCR pages:", len(result["ocr_pages"]))
        print("Chunks prepared:", chapter_chunk_count)

    if not all_documents:

        raise RuntimeError(
            "No textbook chunks were generated. "
            "Database was not modified."
        )

    return all_documents, chapter_reports, batch_id


# --------------------------------------------------
# STEP 3: INSERT NEW CHUNKS
# --------------------------------------------------

def insert_new_chunks(collection, documents, batch_id):

    print("\nInserting new textbook chunks...")

    try:

        insert_result = collection.insert_many(
            documents,
            ordered=True
        )

        new_ids = insert_result.inserted_ids

        if len(new_ids) != len(documents):

            raise RuntimeError(
                "Inserted chunk count does not match "
                "prepared chunk count."
            )

        # Verify inserted batch
        inserted_count = collection.count_documents({
            "ingestion_batch_id": batch_id,
            "status": "active"
        })

        if inserted_count != len(documents):

            raise RuntimeError(
                "Database verification failed after insertion."
            )

        print("New chunks inserted:", inserted_count)

        return new_ids

    except Exception:

        # Roll back any partially inserted new batch.
        collection.delete_many({
            "ingestion_batch_id": batch_id
        })

        raise


# --------------------------------------------------
# STEP 4: REPLACE OLD CHUNKS
# --------------------------------------------------

def replace_old_chunks(collection, new_ids):

    print("\nReplacing previous Class 10 Tamil Mathematics chunks...")

    delete_result = collection.delete_many({

        "class_id": CLASS_ID,
        "subject_name": SUBJECT_NAME,
        "medium": MEDIUM,

        "chapter_number": {
            "$in": [
                chapter["chapter_number"]
                for chapter in CHAPTERS
            ]
        },

        "status": "active",

        "_id": {
            "$nin": new_ids
        }

    })

    print("Old chunks deleted:", delete_result.deleted_count)

    return delete_result.deleted_count


# --------------------------------------------------
# STEP 5: CREATE DATABASE INDEXES
# --------------------------------------------------

def create_indexes(collection):

    collection.create_index([
        ("class_id", 1),
        ("subject_name", 1),
        ("medium", 1),
        ("chapter_number", 1),
        ("status", 1)
    ])

    collection.create_index([
        ("source_file", 1),
        ("page_number", 1)
    ])

    collection.create_index(
        "ingestion_batch_id"
    )

    print("Database indexes created.")


# --------------------------------------------------
# MAIN INGESTION FUNCTION
# --------------------------------------------------

def ingest_textbook():

    print("\n===================================")
    print("EDUGLOW TEXTBOOK INGESTION")
    print("Class 10 - Mathematics - Tamil")
    print("===================================")

    # Validate PDF first
    validate_pdf()

    # Prepare all 8 chapters before database changes
    documents, reports, batch_id = prepare_all_chapters()

    collection = db["textbook_chunks"]

    # Create indexes before inserting data
    create_indexes(collection)

    print("\nTotal chunks prepared:", len(documents))
    print("Batch ID:", batch_id)

    # Insert and verify new chunks
    new_ids = insert_new_chunks(
        collection,
        documents,
        batch_id
    )

    # Delete old chunks only after successful verification
    try:

        deleted_count = replace_old_chunks(
            collection,
            new_ids
        )

    except Exception as error:

        print(
            "\nWARNING: New chunks were inserted, "
            "but old chunks could not be deleted."
        )

        print("Error:", error)

        raise

    # Final report
    print("\n===================================")
    print("TEXTBOOK INGESTION SUCCESSFUL!")
    print("===================================")

    print("Class:", CLASS_ID)
    print("Subject:", SUBJECT_NAME)
    print("Medium:", MEDIUM)
    print("PDF:", PDF_NAME)

    print("\nCHAPTER REPORT")

    for report in reports:

        print(
            f"Chapter {report['chapter_number']}: "
            f"{report['chapter_title']} | "
            f"Pages: {report['start_page']}-{report['end_page']} | "
            f"Extracted: {report['extracted_pages']} | "
            f"OCR: {report['ocr_pages']} | "
            f"Chunks: {report['chunks']}"
        )

    print("\nTotal new chunks:", len(new_ids))
    print("Total old chunks deleted:", deleted_count)
    print("Batch ID:", batch_id)

    print("\nAll 8 chapters are now indexed!")


if __name__ == "__main__":

    ingest_textbook()