
import re
from pathlib import Path
from io import BytesIO

import pymupdf
import pytesseract

from PIL import Image, ImageOps, ImageEnhance


# --------------------------------------------------
# TESSERACT CONFIGURATION
# --------------------------------------------------

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

OCR_DPI = 200
OCR_TIMEOUT = 25

OCR_CONFIG = "--oem 1 --psm 6"

OCR_LANGUAGE = "tam+eng"


# --------------------------------------------------
# TEXT CLEANING
# --------------------------------------------------

def clean_extracted_text(text: str) -> str:

    if not text:
        return ""

    text = text.replace("\x00", "")
    text = text.replace("\ufffd", "")
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


# --------------------------------------------------
# CHECK WHETHER OCR IS REQUIRED
# --------------------------------------------------

def needs_ocr(text: str) -> bool:

    if not text.strip():
        return True

    if len(text.strip()) < 30:
        return True

    if "\ufffd" in text:
        return True

    # Avoid OCR when a reasonable amount of text
    # is already available from the PDF.
    return False


# --------------------------------------------------
# FAST OCR
# --------------------------------------------------

def extract_page_with_ocr(page) -> str:

    pix = page.get_pixmap(
        matrix=pymupdf.Matrix(
            OCR_DPI / 72,
            OCR_DPI / 72
        ),
        alpha=False,
        colorspace=pymupdf.csGRAY
    )

    image = Image.open(
        BytesIO(pix.tobytes("png"))
    )

    image = ImageOps.autocontrast(image)

    image = ImageEnhance.Contrast(
        image
    ).enhance(1.4)

    text = pytesseract.image_to_string(
        image,
        lang=OCR_LANGUAGE,
        config=OCR_CONFIG,
        timeout=OCR_TIMEOUT
    )

    return clean_extracted_text(text)


# --------------------------------------------------
# EXTRACT PDF
# --------------------------------------------------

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
    empty_pages = []

    try:

        with pymupdf.open(file_path) as pdf:

            total_pdf_pages = len(pdf)

            if end_page is None:
                end_page = total_pdf_pages

            if end_page > total_pdf_pages:

                raise ValueError(
                    f"end_page exceeds PDF page count: "
                    f"{total_pdf_pages}"
                )

            if start_page > end_page:

                raise ValueError(
                    "start_page cannot be greater than end_page"
                )

            print(
                f"Processing pages {start_page} to {end_page}"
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

                # OCR only when normal extraction is insufficient.
                if needs_ocr(extracted_text):

                    print(
                        f"OCR page {page_number}..."
                    )

                    try:

                        ocr_text = extract_page_with_ocr(
                            page
                        )

                        used_ocr = True
                        ocr_pages.append(page_number)

                        if ocr_text:

                            # Use OCR output when available.
                            extracted_text = ocr_text

                        else:

                            ocr_failed = True
                            failed_ocr_pages.append(
                                page_number
                            )

                    except Exception as error:

                        print(
                            f"OCR error on page {page_number}: "
                            f"{error}"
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

                    empty_pages.append(page_number)

                    print(
                        f"WARNING: Empty page {page_number}"
                    )

        return {

            "filename": file_path.name,

            "total_pages": total_pdf_pages,

            # Actual pages with readable text.
            "extracted_pages": len(extracted_pages),

            # Pages where OCR was attempted.
            "ocr_pages": ocr_pages,

            "failed_ocr_pages": failed_ocr_pages,

            "empty_pages": empty_pages,

            "pages": extracted_pages,

            "full_text": "\n\n".join(
                page["text"]
                for page in extracted_pages
            )

        }

    except Exception as error:

        raise RuntimeError(
            f"PDF extraction failed: {error}"
        ) from error
