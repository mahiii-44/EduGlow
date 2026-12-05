
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from app.ai.pdf_extractor import extract_text_from_pdf
from app.ai.text_chunker import split_text_into_chunks
from app.database.connection import db


PDF_NAME = "class-10-mathematics-tamil-medium.pdf"

PDF_PATH = (
    Path(__file__).resolve().parents[2]
    / "uploads"
    / "pdfs"
    / PDF_NAME
)

CHAPTER_NUMBER = 1
CHAPTER_TITLE = "உறவுகளும் சார்புகளும்"

START_PAGE = 7
END_PAGE = 42

# Tentative mapping: PDF page 8 = printed page 2
PRINTED_PAGE_OFFSET = 6

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


def ingest_textbook():

    if not PDF_PATH.exists():
        raise FileNotFoundError(
            f"Textbook PDF not found: {PDF_PATH}"
        )

    print("\nStarting Chapter 1 ingestion...")

    # Step 1: Extract all pages before modifying MongoDB
    result = extract_text_from_pdf(
        str(PDF_PATH),
        start_page=START_PAGE,
        end_page=END_PAGE
    )

    expected_pages = END_PAGE - START_PAGE + 1

    if result["extracted_pages"] != expected_pages:
        raise RuntimeError(
            f"Expected {expected_pages} pages, "
            f"but extracted {result['extracted_pages']}. "
            "Existing database data was not modified."
        )

    if result["failed_ocr_pages"]:
        raise RuntimeError(
            f"OCR failed on pages: {result['failed_ocr_pages']}. "
            "Existing database data was not modified."
        )

    extracted_page_numbers = {
        page["page_number"]
        for page in result["pages"]
    }

    expected_page_numbers = set(
        range(START_PAGE, END_PAGE + 1)
    )

    if extracted_page_numbers != expected_page_numbers:
        raise RuntimeError(
            "Some PDF pages are missing. "
            "Existing database data was not modified."
        )

    # Step 2: Prepare new chunks
    collection = db["textbook_chunks"]

    documents = []
    chunk_index = 0

    batch_id = str(uuid4())
    ingestion_time = datetime.now(timezone.utc)

    print("\nPreparing textbook chunks...")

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

            documents.append({

                "class_id": 10,
                "subject_name": "Mathematics",
                "medium": "Tamil",

                "source_file": PDF_NAME,

                "chapter_number": CHAPTER_NUMBER,
                "chapter_title": CHAPTER_TITLE,

                "page_number": pdf_page_number,
                "printed_page_number": printed_page_number,

                "chunk_index": chunk_index,
                "text": chunk,

                "used_ocr": page["used_ocr"],
                "ocr_failed": page["ocr_failed"],
                "has_ocr_errors": page["has_ocr_errors"],

                "text_length": len(chunk),

                "ingestion_batch_id": batch_id,

                "status": "active",
                "created_at": ingestion_time

            })

            chunk_index += 1

    if not documents:
        raise RuntimeError(
            "No textbook chunks were generated. "
            "Existing database data was not modified."
        )

    print("Pages extracted:", result["extracted_pages"])
    print("OCR pages:", len(result["ocr_pages"]))
    print("Chunks prepared:", len(documents))
    print("Batch ID:", batch_id)

    # Step 3: Insert new chunks first
    # Old chunks remain untouched if insertion fails.
    print("\nInserting new chunks...")

    insert_result = collection.insert_many(
        documents,
        ordered=True
    )

    new_ids = insert_result.inserted_ids

    if len(new_ids) != len(documents):
        raise RuntimeError(
            "Not all chunks were inserted. "
            "Previous chunks have been preserved."
        )

    # Step 4: Remove previous chunks only after successful insertion
    print("\nRemoving previous Chapter 1 chunks...")

    delete_result = collection.delete_many({
        "source_file": PDF_NAME,
        "chapter_number": CHAPTER_NUMBER,
        "_id": {"$nin": new_ids}
    })

    # Step 5: Create indexes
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

    # Step 6: Final report
    print("\nChapter 1 ingestion successful!")

    print("PDF:", PDF_NAME)
    print("PDF pages:", START_PAGE, "to", END_PAGE)
    print("Pages extracted:", result["extracted_pages"])
    print("OCR pages:", len(result["ocr_pages"]))
    print("OCR failed pages:", len(result["failed_ocr_pages"]))
    print("New chunks inserted:", len(new_ids))
    print("Old chunks deleted:", delete_result.deleted_count)
    print("Batch ID:", batch_id)


if __name__ == "__main__":
    ingest_textbook()
