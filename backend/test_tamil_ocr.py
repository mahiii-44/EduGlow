
import fitz
import pytesseract
from PIL import Image
from io import BytesIO

PDF_PATH = "uploads/pdfs/class-10-mathematics-tamil-medium.pdf"

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

with fitz.open(PDF_PATH) as pdf:

    # PDF page 8 (Python index 7)
    page = pdf[7]

    # Render page at 300 DPI
    pix = page.get_pixmap(
        matrix=fitz.Matrix(300 / 72, 300 / 72),
        alpha=False
    )

    image = Image.open(
        BytesIO(pix.tobytes("png"))
    )

    # Tamil + English OCR
    text = pytesseract.image_to_string(
        image,
        lang="tam+eng",
        config="--psm 6"
    )

    print("\n========== TAMIL OCR RESULT ==========\n")
    print(text[:3000])
    print("\n========== END ==========")
