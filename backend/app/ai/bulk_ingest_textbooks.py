
import re
import time
import hashlib
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote
from uuid import uuid4
from datetime import datetime, timezone

import requests
import pymupdf
from bs4 import BeautifulSoup

from app.ai.pdf_extractor import extract_text_from_pdf
from app.ai.text_chunker import split_text_into_chunks
from app.database.connection import db


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_URL = "https://padanool.in"

PDF_DIR = Path(__file__).resolve().parents[2] / "uploads" / "pdfs"

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

COLLECTION = db["textbook_chunks"]

# Stores completed / failed / processing status.
MANIFEST = db["textbook_ingestion_manifest"]

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 EduGlow Textbook Downloader"
})

REQUEST_TIMEOUT = 90

DOWNLOAD_BOOKS = True
INGEST_BOOKS = True

# None = all books. Use 2 for testing.
MAX_BOOKS = None

# Resume automatically from previously completed books.
RESUME_INGESTION = True


# --------------------------------------------------
# COMMON HELPERS
# --------------------------------------------------

def now_utc():
    return datetime.now(timezone.utc)


def get_book_key(book):
    """
    Unique key based on class, medium, subject and PDF URL.
    """
    raw = "|".join([
        str(book["class_id"]),
        book["medium"].lower(),
        book["subject"].strip().lower(),
        book["pdf_url"]
    ])

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()


def get_book_query(book):
    return {
        "class_id": book["class_id"],
        "subject_name": book["subject"],
        "medium": book["medium"],
        "source_url": book["pdf_url"],
        "status": "active"
    }


def update_manifest(book, status, **extra):
    """
    Save the current ingestion status in MongoDB.
    """

    key = get_book_key(book)

    data = {
        "book_key": key,
        "class_id": book["class_id"],
        "subject": book["subject"],
        "medium": book["medium"],
        "detail_url": book["detail_url"],
        "pdf_url": book["pdf_url"],
        "status": status,
        "updated_at": now_utc()
    }

    data.update(extra)

    MANIFEST.update_one(
        {"book_key": key},
        {
            "$set": data,
            "$setOnInsert": {
                "created_at": now_utc()
            }
        },
        upsert=True
    )


def get_existing_chunk_count(book):
    return COLLECTION.count_documents(
        get_book_query(book)
    )


def is_book_completed(book):
    """
    Checks both the manifest and old textbook_chunks.

    This also recognizes books ingested before the
    manifest system was introduced.
    """

    if not RESUME_INGESTION:
        return False

    existing_count = get_existing_chunk_count(book)

    if existing_count > 0:

        update_manifest(
            book,
            "completed",
            chunks=existing_count,
            resumed_from_existing_data=True
        )

        return True

    manifest = MANIFEST.find_one({
        "book_key": get_book_key(book),
        "status": "completed"
    })

    if manifest:
        # A completed manifest without active chunks
        # should not cause the book to be skipped.
        return False

    return False


# --------------------------------------------------
# WEBSITE REQUEST
# --------------------------------------------------

def get_soup(url):

    response = SESSION.get(
        url,
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    return BeautifulSoup(
        response.text,
        "html.parser"
    )


# --------------------------------------------------
# MEDIUM PAGE URL
# --------------------------------------------------

def get_medium_url(class_id, medium):

    return (
        f"{BASE_URL}/class-{class_id}/"
        f"{medium.lower()}-medium/"
    )


# --------------------------------------------------
# DISCOVER BOOKS
# --------------------------------------------------

def clean_book_title(title):

    title = " ".join(title.split())

    title = re.sub(
        r"^[\s·•|–—-]+",
        "",
        title
    )

    title = re.sub(
        r"\s+",
        " ",
        title
    )

    return title.strip()


def discover_books():

    books = []

    for class_id in range(1, 13):

        print(f"\nSearching Class {class_id}...")

        for medium in ["Tamil", "English"]:

            medium_url = get_medium_url(
                class_id,
                medium
            )

            try:
                soup = get_soup(medium_url)

            except requests.RequestException as error:

                print(
                    f"Page unavailable: Class {class_id} "
                    f"{medium}: {error}"
                )

                continue

            prefix = (
                f"/class-{class_id}/"
                f"{medium.lower()}-medium/"
            )

            subject_links = {}

            for anchor in soup.select("a[href]"):

                href = anchor.get("href", "").strip()

                absolute_url = urljoin(
                    BASE_URL,
                    href
                )

                path = urlparse(absolute_url).path

                if not path.startswith(prefix):
                    continue

                remaining = path[len(prefix):].strip("/")

                if not remaining or "/" in remaining:
                    continue

                if remaining.lower() in ["download", "pdf"]:
                    continue

                subject_links[absolute_url] = (
                    anchor.get_text(" ", strip=True)
                )

            for detail_url, link_title in subject_links.items():

                try:

                    detail_soup = get_soup(detail_url)

                    heading = detail_soup.find("h1")

                    book_title = (
                        heading.get_text(" ", strip=True)
                        if heading
                        else link_title
                    )

                    book_title = re.sub(
                        rf"^Class\s+{class_id}\s*",
                        "",
                        book_title,
                        flags=re.IGNORECASE
                    )

                    book_title = clean_book_title(book_title)

                    pdf_url = None

                    for anchor in detail_soup.select("a[href]"):

                        href = anchor.get("href", "").strip()

                        absolute = urljoin(
                            BASE_URL,
                            href
                        )

                        parsed_path = (
                            urlparse(absolute).path.lower()
                        )

                        if (
                            "/dl/" in parsed_path
                            or parsed_path.endswith(".pdf")
                        ):
                            pdf_url = absolute
                            break

                    if not pdf_url:

                        print(
                            "PDF link not found:",
                            book_title
                        )

                        continue

                    books.append({
                        "class_id": class_id,
                        "subject": book_title,
                        "medium": medium,
                        "detail_url": detail_url,
                        "pdf_url": pdf_url
                    })

                    print(
                        "FOUND:",
                        class_id,
                        medium,
                        book_title
                    )

                    time.sleep(0.15)

                except Exception as error:

                    print(
                        "Book discovery error:",
                        detail_url,
                        error
                    )

    # Remove duplicate PDF URLs.
    unique = {}

    for book in books:
        unique[book["pdf_url"]] = book

    books = list(unique.values())

    if MAX_BOOKS is not None:
        books = books[:MAX_BOOKS]

    print("\nTotal books discovered:", len(books))

    return books


# --------------------------------------------------
# GET LOCAL PDF PATH
# --------------------------------------------------

def get_pdf_path(book):

    folder = (
        PDF_DIR
        / f"class-{book['class_id']:02d}"
        / book["medium"].lower()
    )

    original_name = unquote(
        Path(urlparse(book["pdf_url"]).path).name
    )

    if not original_name.lower().endswith(".pdf"):
        original_name += ".pdf"

    safe_name = re.sub(
        r'[<>:"/\\|?*]',
        "_",
        original_name
    )

    return folder / safe_name


# --------------------------------------------------
# DOWNLOAD PDF
# --------------------------------------------------

def download_pdf(book):

    pdf_path = get_pdf_path(book)

    pdf_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if pdf_path.exists() and pdf_path.stat().st_size > 0:

        try:

            with pymupdf.open(pdf_path) as pdf:

                if len(pdf) > 0:

                    print(
                        "Already downloaded:",
                        pdf_path.name
                    )

                    return pdf_path

        except Exception:
            print("Existing PDF is invalid. Downloading again.")

    print("\nDownloading:", book["subject"])
    print(
        "Class:",
        book["class_id"],
        "| Medium:",
        book["medium"]
    )

    temporary_path = pdf_path.with_suffix(".part")

    try:

        with SESSION.get(
            book["pdf_url"],
            stream=True,
            timeout=REQUEST_TIMEOUT
        ) as response:

            response.raise_for_status()

            content_type = response.headers.get(
                "Content-Type",
                ""
            ).lower()

            if (
                "text/html" in content_type
                and "pdf" not in content_type
            ):
                raise RuntimeError(
                    "Download URL returned HTML instead of PDF."
                )

            with open(temporary_path, "wb") as file:

                for block in response.iter_content(
                    chunk_size=1024 * 1024
                ):

                    if block:
                        file.write(block)

        with pymupdf.open(temporary_path) as pdf:

            if len(pdf) == 0:
                raise RuntimeError("Empty PDF.")

        temporary_path.replace(pdf_path)

        print(
            "DOWNLOAD SUCCESS:",
            pdf_path.name,
            f"({pdf_path.stat().st_size // (1024 * 1024)} MB)"
        )

        return pdf_path

    except Exception:

        if temporary_path.exists():
            temporary_path.unlink()

        raise


# --------------------------------------------------
# AUTOMATIC CHAPTER DETECTION
# --------------------------------------------------

CHAPTER_PATTERN = re.compile(
    r"^\s*(?:"
    r"CHAPTER|UNIT|LESSON|"
    r"பாடம்|அலகு|இயல்"
    r")\s*[-.:]?\s*(\d{1,2})\s*[-.:)]?\s*(.*)$",
    re.IGNORECASE
)


def detect_chapters(pages, book_title):

    detected = {}

    for page in pages:

        page_number = page["page_number"]

        lines = page["text"].splitlines()

        for index, line in enumerate(lines):

            cleaned = " ".join(line.split())

            if not cleaned:
                continue

            match = CHAPTER_PATTERN.match(cleaned)

            if not match:
                continue

            number = int(match.group(1))

            if number < 1 or number > 50:
                continue

            title = match.group(2).strip()

            if not title and index + 1 < len(lines):
                title = " ".join(
                    lines[index + 1].split()
                )

            if not title:
                title = f"Chapter {number}"

            if number not in detected:

                detected[number] = {
                    "number": number,
                    "title": title[:150],
                    "start": page_number
                }

            break

    chapters = sorted(
        detected.values(),
        key=lambda item: item["start"]
    )

    if not chapters:

        print(
            "WARNING: Chapter headings not detected:",
            book_title
        )

        return [{
            "number": 1,
            "title": book_title,
            "start": 1
        }]

    cleaned_chapters = []

    for chapter in chapters:

        if (
            cleaned_chapters
            and chapter["start"] <= cleaned_chapters[-1]["start"]
        ):
            continue

        cleaned_chapters.append(chapter)

    return cleaned_chapters


# --------------------------------------------------
# PREPARE TEXTBOOK CHUNKS
# --------------------------------------------------

def prepare_textbook(book, pdf_path):

    with pymupdf.open(pdf_path) as pdf:
        total_pages = len(pdf)

    if total_pages <= 0:
        raise RuntimeError("PDF contains no pages.")

    print("\nExtracting:", pdf_path.name)
    print("Total pages:", total_pages)

    result = extract_text_from_pdf(
        str(pdf_path),
        start_page=1,
        end_page=total_pages
    )

    pages = result.get("pages", [])

    if not pages:
        raise RuntimeError(
            f"No text extracted from {pdf_path.name}"
        )

    failed_pages = result.get("failed_ocr_pages", [])
    empty_pages = result.get("empty_pages", [])

    if failed_pages:
        print("WARNING: OCR failures:", failed_pages)

    if empty_pages:
        print("WARNING: Empty pages:", empty_pages)

    chapters = detect_chapters(
        pages,
        book["subject"]
    )

    chapter_ranges = []

    for index, chapter in enumerate(chapters):

        start = chapter["start"]

        if index + 1 < len(chapters):
            end = chapters[index + 1]["start"] - 1
        else:
            end = total_pages

        chapter_ranges.append({
            **chapter,
            "start": start,
            "end": end
        })

    batch_id = str(uuid4())
    now = now_utc()

    documents = []
    reports = []

    for chapter in chapter_ranges:

        chapter_pages = [
            page for page in pages
            if chapter["start"]
            <= page["page_number"]
            <= chapter["end"]
        ]

        chunk_index = 0

        for page in chapter_pages:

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
                    "source_file": pdf_path.name,
                    "source_url": book["pdf_url"],
                    "chapter_number": chapter["number"],
                    "chapter_title": chapter["title"],
                    "page_number": page["page_number"],
                    "printed_page_number": page["page_number"],
                    "chunk_index": chunk_index,
                    "text": chunk,
                    "text_length": len(chunk),
                    "used_ocr": page.get("used_ocr", False),
                    "ocr_failed": page.get("ocr_failed", False),
                    "has_ocr_errors": page.get("has_ocr_errors", False),
                    "ingestion_batch_id": batch_id,
                    "status": "active",
                    "created_at": now
                })

                chunk_index += 1

        if chunk_index:

            reports.append({
                "chapter_number": chapter["number"],
                "chapter_title": chapter["title"],
                "start_page": chapter["start"],
                "end_page": chapter["end"],
                "chunks": chunk_index
            })

            print(
                f"Chapter {chapter['number']}: "
                f"{chapter['title']} - {chunk_index} chunks"
            )

    if not documents:
        raise RuntimeError(
            f"No chunks generated: {pdf_path.name}"
        )

    return documents, reports, batch_id


# --------------------------------------------------
# SAVE TO MONGODB
# --------------------------------------------------

def save_textbook(book, pdf_path):

    documents, reports, batch_id = prepare_textbook(
        book,
        pdf_path
    )

    old_chunks_query = get_book_query(book)

    try:

        result = COLLECTION.insert_many(
            documents,
            ordered=True
        )

        inserted_count = COLLECTION.count_documents({
            "ingestion_batch_id": batch_id,
            "status": "active"
        })

        if inserted_count != len(documents):
            raise RuntimeError(
                "Inserted chunk verification failed."
            )

        # Delete previous active chunks only after
        # the new batch has been inserted and verified.
        COLLECTION.delete_many({
            **old_chunks_query,
            "ingestion_batch_id": {"$ne": batch_id}
        })

    except Exception:

        COLLECTION.delete_many({
            "ingestion_batch_id": batch_id
        })

        raise

    # Update chapter metadata.
    for chapter in reports:

        db.chapters.update_one(
            {
                "class_id": book["class_id"],
                "subject_name": book["subject"],
                "medium": book["medium"],
                "chapter_number": chapter["chapter_number"]
            },
            {
                "$set": {
                    "class_id": book["class_id"],
                    "subject_name": book["subject"],
                    "medium": book["medium"],
                    "chapter_number": chapter["chapter_number"],
                    "chapter_title": chapter["chapter_title"],
                    "source_file": pdf_path.name,
                    "source_url": book["pdf_url"],
                    "status": "active"
                }
            },
            upsert=True
        )

    return {
        "class_id": book["class_id"],
        "subject": book["subject"],
        "medium": book["medium"],
        "pdf": pdf_path.name,
        "chapters": len(reports),
        "chunks": len(result.inserted_ids),
        "batch_id": batch_id
    }


# --------------------------------------------------
# MAIN INGESTION
# --------------------------------------------------

def ingest_all_textbooks():

    PDF_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\n===================================")
    print("EDUGLOW - ALL CLASS TEXTBOOK SYSTEM")
    print("===================================")

    print("Resume enabled:", RESUME_INGESTION)

    books = discover_books()

    if not books:
        raise RuntimeError(
            "No books found on Padanool."
        )

    success_count = 0
    skipped_count = 0
    failed_count = 0
    total_chunks = 0

    for index, book in enumerate(books, start=1):

        print(
            f"\n========== BOOK {index}/{len(books)} =========="
        )

        print(
            "Class:",
            book["class_id"],
            "| Medium:",
            book["medium"],
            "| Subject:",
            book["subject"]
        )

        try:

            # Skip books that already have active chunks.
            if INGEST_BOOKS and is_book_completed(book):

                existing_count = get_existing_chunk_count(book)

                print(
                    "SKIPPED - Already ingested:",
                    book["subject"],
                    "| Existing chunks:",
                    existing_count
                )

                skipped_count += 1
                success_count += 1
                total_chunks += existing_count

                continue

            update_manifest(
                book,
                "processing",
                error=None
            )

            if DOWNLOAD_BOOKS:

                pdf_path = download_pdf(book)

            else:

                pdf_path = get_pdf_path(book)

            if not pdf_path.exists():
                raise FileNotFoundError(pdf_path)

            if INGEST_BOOKS:

                report = save_textbook(
                    book,
                    pdf_path
                )

                total_chunks += report["chunks"]

                # Mark completed only after MongoDB save succeeds.
                update_manifest(
                    book,
                    "completed",
                    chunks=report["chunks"],
                    chapters=report["chapters"],
                    source_file=report["pdf"],
                    batch_id=report["batch_id"],
                    error=None,
                    completed_at=now_utc()
                )

                print("INGESTION SUCCESS:", report)

            else:

                update_manifest(
                    book,
                    "downloaded",
                    source_file=pdf_path.name
                )

                print("DOWNLOAD ONLY SUCCESS:", pdf_path.name)

            success_count += 1

        except Exception as error:

            failed_count += 1

            try:
                update_manifest(
                    book,
                    "failed",
                    error=str(error)[:2000],
                    failed_at=now_utc()
                )
            except Exception as manifest_error:
                print("Manifest update failed:", manifest_error)

            print(
                "BOOK FAILED:",
                book["subject"],
                "|",
                repr(error)
            )

            continue

    print("\n===================================")
    print("EDUGLOW BULK INGESTION FINISHED")
    print("===================================")
    print("Books found:", len(books))
    print("Successful:", success_count)
    print("Skipped:", skipped_count)
    print("Failed:", failed_count)
    print("Total chunks:", total_chunks)

    print("\nResume information saved in:")
    print("MongoDB collection: textbook_ingestion_manifest")


if __name__ == "__main__":
    ingest_all_textbooks()
