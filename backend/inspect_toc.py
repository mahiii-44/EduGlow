
import pymupdf
from pathlib import Path

folder = Path("uploads/pdfs")

files = [
    "class-10-tamil-tamil-medium.pdf",
    "10th_English_Text.pdf",
    "10th_Science_TM_Text.pdf",
    "10th_Social Science_TM_Text.pdf"
]

with open("textbook_toc.txt", "w", encoding="utf-8") as out:
    for filename in files:
        path = folder / filename
        out.write(f"\n\n========== {filename} ==========\n")

        if not path.exists():
            out.write("PDF NOT FOUND\n")
            continue

        doc = pymupdf.open(path)

        for i in range(min(15, len(doc))):
            text = doc[i].get_text()
            out.write(f"\n--- PDF PAGE {i+1} ---\n")
            out.write(text[:5000] + "\n")

print("Extraction completed!")
