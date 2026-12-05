
import pymupdf
import pytesseract
from PIL import Image, ImageOps, ImageEnhance
from pathlib import Path
from io import BytesIO
import re


# Tesseract OCR executable
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


def clean_extracted_text(text: str) -> str:
    if not text:
        return ""

    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def needs_ocr(text: str) -> bool:
    return (
        not text.strip()
        or "\ufffd" in text
    )


def extract_page_with_ocr(page) -> str:

    # Render PDF page at 400 DPI
    pix = page.get_pixmap(
        matrix=pymupdf.Matrix(400 / 72, 400 / 72),
        alpha=False
    )

    image = Image.open(
        BytesIO(pix.tobytes("png"))
    )

    # Convert to grayscale
    gray = ImageOps.grayscale(image)

    # Improve contrast
    enhanced = ImageEnhance.Contrast(
        gray
    ).enhance(1.8)

    # Tamil + English OCR
    text = pytesseract.image_to_string(
        enhanced,
        lang="tam+eng",
        config="--psm 3"
    )

    return clean_extracted_text(text)


def extract_text_from_pdf(
    pdf_path: str,
    start_page: int = 1,
    end_page: int | None = None
) -> dict:

    file_path = Path(pdf_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"PDF file not found: {file_path}"
        )

    if start_page < 1:
        raise ValueError(
            "start_page must be at least 1"
        )

    extracted_pages = []
    ocr_pages = []
    failed_ocr_pages = []

    try:

        with pymupdf.open(file_path) as pdf:

            total_pdf_pages = len(pdf)

            if end_page is None:
                end_page = total_pdf_pages

            if end_page > total_pdf_pages:
                raise ValueError(
                    f"end_page exceeds PDF page count: {total_pdf_pages}"
                )

            if start_page > end_page:
                raise ValueError(
                    "start_page cannot be greater than end_page"
                )

            print(
                f"Processing PDF pages {start_page} to {end_page}..."
            )

            for page_number in range(
                start_page,
                end_page + 1
            ):

                page = pdf[page_number - 1]

                raw_text = page.get_text(
                    "text",
                    sort=True
                )

                extracted_text = clean_extracted_text(
                    raw_text
                )

                used_ocr = False
                ocr_failed = False

                if needs_ocr(extracted_text):

                    print(
                        f"Running Tamil OCR on page {page_number}..."
                    )

                    try:

                        ocr_text = extract_page_with_ocr(
                            page
                        )

                        used_ocr = True
                        ocr_pages.append(page_number)

                        # Prefer non-empty OCR output
                        if ocr_text:
                            extracted_text = ocr_text
                        else:
                            ocr_failed = True
                            failed_ocr_pages.append(
                                page_number
                            )

                    except Exception as ocr_error:

                        print(
                            f"OCR failed on page {page_number}: "
                            f"{ocr_error}"
                        )

                        ocr_failed = True
                        failed_ocr_pages.append(
                            page_number
                        )

                if extracted_text:

                    extracted_pages.append({

                        "page_number": page_number,

                        "text": extracted_text,

                        "used_ocr": used_ocr,

                        "ocr_failed": ocr_failed,

                        "has_ocr_errors": (
                            "\ufffd" in extracted_text
                        )

                    })

                else:

                    print(
                        f"No readable text on page {page_number}"
                    )

        return {

            "filename": file_path.name,

            "total_pages": total_pdf_pages,

            "extracted_pages": len(extracted_pages),

            "ocr_pages": ocr_pages,

            "failed_ocr_pages": failed_ocr_pages,

            "pages": extracted_pages,

            "full_text": "\n\n".join(
                page["text"]
                for page in extracted_pages
            )

        }

    except Exception as error:

        raise RuntimeError(
            f"PDF text extraction failed: {str(error)}"
        ) from error
