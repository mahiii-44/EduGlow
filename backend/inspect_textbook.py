
from pathlib import Path
import fitz

PDF_PATH = (
    Path(__file__).resolve().parent
    / "uploads"
    / "pdfs"
    / "class-10-mathematics-tamil-medium.pdf"
)

def inspect_textbook():
    if not PDF_PATH.exists():
        print("PDF not found:", PDF_PATH)
        return

    document = fitz.open(PDF_PATH)

    print("Total pages:", len(document))

    for index in range(min(20, len(document))):
        text = document[index].get_text("text")

        print("\n" + "=" * 60)
        print("PDF PAGE:", index + 1)
        print("=" * 60)
        print(text[:1800])

    document.close()


if __name__ == "__main__":
    inspect_textbook()
