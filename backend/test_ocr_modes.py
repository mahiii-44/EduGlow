
import pymupdf
import pytesseract
from PIL import Image, ImageOps, ImageEnhance
from io import BytesIO

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

pdf_path = "uploads/pdfs/class-10-mathematics-tamil-medium.pdf"

with pymupdf.open(pdf_path) as pdf:
    page = pdf[8]

    pix = page.get_pixmap(
        matrix=pymupdf.Matrix(400 / 72, 400 / 72),
        alpha=False
    )

    image = Image.open(BytesIO(pix.tobytes("png")))

    # Grayscale
    gray = ImageOps.grayscale(image)

    # Improve contrast
    enhanced = ImageEnhance.Contrast(gray).enhance(1.8)

    # Threshold
    threshold = enhanced.point(
        lambda pixel: 255 if pixel > 170 else 0
    )

    for name, processed_image in [
        ("GRAYSCALE", gray),
        ("CONTRAST", enhanced),
        ("THRESHOLD", threshold)
    ]:
        print(f"\n{'='*20} {name} {'='*20}")

        text = pytesseract.image_to_string(
            processed_image,
            lang="tam+eng",
            config="--psm 3"
        )

        print(text[:1500])
