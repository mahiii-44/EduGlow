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
        doc = pymupdf.open(folder / filename)
        out.write(f"\n\n========== {filename} ==========\n")
        for i, page in enumerate(doc):
            text = page.get_text()
            if any(word in text.lower() for word in ["பொருளடக்கம்", "பாடப்பொருள்", "contents"]):
                out.write(f"\nPDF PAGE {i+1}\n{text[:7000]}\n")

print("TOC extraction completed!")
